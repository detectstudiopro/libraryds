# LIBRARYDS — FICHA DE TAREA
# Consultas IA · «Texto → Imatge» ignora la instrucción: el prompt no se traduce cuando la cadena de IA local no responde

Identificador: `CONSULTAS-PROMPT-TRADUCCION-001` · Estado: **COMPLETADA**

## 1. Qué se pedía

«De texto a imagen, no hace nada de lo que le pido en el campo instrucció. Fíjate.» (medido: el generador recibía el prompt en catalán y devolvía una imagen de catálogo).

## 2. Qué se ha hecho

El prompt del generador se traduce siempre: primero con la cadena de IA propia y, si está caída, con MyMemory (gratis, sin clave). Si ni así se puede, se dice en lugar de devolver una imagen genérica.

## 3. Trazabilidad

- 19/11/2026: encargo recibido y archivado, con las capturas del propietario
- Visto por el propietario: «De texto a imagen, no hace nada de lo que le pido en el campo instrucció». Captura: «Tipo: texto_a_imagen · sin traducer» y una imagen que no tenía nada que ver.
- 19/11/2026: RESUELTO y comprobado con pruebas (51/51 en servicios externos)
- 19/11/2026: DESPLEGADA y verificada en produccion (v3.20.17): /health → 3.20.17 y correo real con el asunto en catalan

## 4. Criterios de aceptación

- La instrucción en catalán o español se traduce al inglés SIEMPRE (aunque la cadena local esté caída)
- El generador devuelve una imagen acorde con lo que se pide
- Si no se puede traducir, se dice en el resultado en lugar de devolver una imagen genérica
- Coste 0 (MyMemory, sin clave, cuota amplia) y comprobado con una instrucción real del propietario

---
*Ficha generada el 20/11/2026 a partir del registro de la tarea en `cola.json`.
El relato completo de cada sesión queda en `CHANGELOG.md` y `PROGRESO.md`.*
