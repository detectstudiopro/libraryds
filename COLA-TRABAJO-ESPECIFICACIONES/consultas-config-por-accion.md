# LIBRARYDS — FICHA DE TAREA
# Consultas IA · poder configurar la IA por ACCIÓN (análisis de imagen, texto→imagen, imagen→imagen, mejorar), no solo una por pestaña

Identificador: `CONSULTAS-CONFIG-POR-ACCION-001` · Estado: **RESUELTA_EN_LOCAL**

## 1. Qué se pedía

«¿Cómo configuro para cada acción dentro de Consultas IA? Solo puedo asignar una IA para una pestaña completa, y hay funciones de Consultas IA que me piden que lo configure.» Y además: que muestre solo los modelos que funcionan para cada tarea, que sea global para todos los usuarios y que si se cae un modelo se pueda cambiar desde admin.

## 2. Qué se ha hecho

Se puede asignar un motor a cada acción de Consultas IA desde Administración, con los modelos filtrados por tarea. La asignación es global y se aplica a todos los usuarios al cambiarla.

## 3. Trazabilidad

- 19/11/2026: encargo recibido y archivado, con las capturas del propietario
- Pedido del propietario: «Como configuro para cada acción dentro de Consultas IA? Solo puedo asignar una IA para una pestaña completa, y hay funciones de Consultas IA que me piden que lo configure».
- 20/11/2026: RESUELTO — el panel de asignaciones ofrece una función por acción de Consultas IA (análisis de imagen, texto→imagen, imagen→imagen, mejorar), además de las de texto de siempre
- 20/11/2026: el servidor manda la lista de funciones con el TIPO de modelo que admite cada una, y el selector solo ofrece los modelos válidos para la tarea (visión frente a texto/imagen)
- 20/11/2026: la asignación vive en config_ia.json (flm_asignacion): GLOBAL para todos los usuarios; al cambiarla desde Administración se aplica en la siguiente petición de cada usuario
- 20/11/2026: funciones nuevas creadas y usadas de verdad en el backend: consultas_imagen (análisis) y consultas_texto_imagen (traducción del prompt)
- 20/11/2026: pruebas nuevas en backend/pruebas_admin_ia.py (59/59) y sin regresión en las demás baterías

## 4. Criterios de aceptación

- En Administración se puede asignar un motor/modelo a cada acción de Consultas IA
- Las asignaciones existentes siguen funcionando (sin romper lo configurado)
- Se ve qué acción usa qué motor, desde el propio panel si hace falta
- Comprobado con dos acciones distintas configuradas distintas

---
*Ficha generada el 20/11/2026 a partir del registro de la tarea en `cola.json`.
El relato completo de cada sesión queda en `CHANGELOG.md` y `PROGRESO.md`.*
