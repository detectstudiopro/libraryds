# LIBRARYDS — FICHA DE TAREA
# Correo · la plantilla de «Novetats» debe salir con las novedades reales de la última versión (y ser editable si no hay)

Identificador: `CORREO-PLANTILLA-NOVEDADES-001` · Estado final: **COMPLETADA**

## 1. Qué se pedía

«En el desplegable Novetats, estaría bien que se alimentara de las novedades de la última versión. Si no hubiera, que fuera editable.»

## 2. Qué se hizo (resumen)

La plantilla de «Novetats» se rellena con las novedades reales de la versión en curso (del almacén o del CHANGELOG, ya traducidas); si no hay, queda la plantilla editable.

## 3. Trazabilidad

- 19/11/2026: encargo recibido y archivado, con la captura del propietario
- 19/11/2026: RESUELTO — /api/admin/correo/redaccion devuelve además las novedades reales (version + puntos ya traducidos) y el frontal las sustituye en la plantilla
- 19/11/2026: la sustitución es línea a línea (la expresión regular se atragantaba con los corchetes dentro del texto)
- 19/11/2026: pruebas nuevas en pruebas_frontend/correo_admin.js (0 fallos)
- 19/11/2026: DESPLEGADA y verificada en produccion (v3.20.14 y v3.20.15)

## 4. Criterios de aceptación

- Al elegir «Novetats», el cuerpo se rellena con las novedades REALES de la última versión (almacén o CHANGELOG)
- Si no hay novedades, se rellena con la plantilla editable de siempre: • [Nom de la funció]: [explicació…] • [Millora addicional]: [detall curt…]
- En el idioma elegido, como el resto del cuadro
- Sigue siendo editable antes de enviar

---
*Ficha generada el 19/11/2026 a partir del registro de la tarea en `cola.json`.
El relato completo de cada sesión queda en `CHANGELOG.md` y `PROGRESO.md`.*
