# LIBRARYDS — FICHA DE TAREA
# Novedades · los usuarios Free/Pro deben ver solo mejoras de la app; los cambios internos solo para Admin; y todo en el idioma elegido

Identificador: `NOVEDADES-AUDIENCIA-001` · Estado final: **COMPLETADA**

## 1. Qué se pedía

«Los textos que deben aparecer a un usuario Free o Pro deben ser de mejoras solo, no de cambios internos. Estos solo deben aparecer a los usuarios Admin. Y deben ir en el idioma escogido en la app.»

## 2. Qué se hizo (resumen)

Free y Pro ven solo las mejoras de la app; lo interno va con la marca 🔧 y solo lo ve el Admin. Todo sale en el idioma elegido, incluido lo del almacén.

## 3. Trazabilidad

- 19/11/2026: encargo recibido y archivado
- 19/11/2026: primera lectura del codigo — el almacen (novedades.json) YA distingue audiencia (todos | admin) y puntos_admin; lo que viene del CHANGELOG parece mezclarlos. La traduccion existe para el CHANGELOG, no para lo que se guarda a mano desde Administracion
- 19/11/2026: elegido con el propietario: marca 🔧 en el CHANGELOG; 55 viñetas internas marcadas
- 19/11/2026: RESUELTO — _puntos_bloque/puntos_version/historial/vista aceptan solo_usuario; las rutas la pasan (rol != admin); el almacén traduce lo que solo está en español (misma caché que el CHANGELOG)
- 19/11/2026: pruebas nuevas en backend/pruebas_novedades.py: 128/128
- 19/11/2026: DESPLEGADA y verificada en produccion (v3.20.14 y v3.20.15)

## 4. Criterios de aceptación

- Free y Pro ven SOLO novedades de funciones nuevas de la app, nunca cambios internos ni notas de desarrollo
- Admin ve, además, los mensajes internos y los cambios técnicos
- Vale tanto para el aviso automático como para el historial
- Funciona con las notas del almacén (Administración) Y con el CHANGELOG cuando el almacén está vacío
- Todo sale en el idioma elegido en la app (es/ca/en), incluido lo que se guarde desde Administración
- Comprobado con una cuenta Free, una Pro y el Admin

---
*Ficha generada el 19/11/2026 a partir del registro de la tarea en `cola.json`.
El relato completo de cada sesión queda en `CHANGELOG.md` y `PROGRESO.md`.*
