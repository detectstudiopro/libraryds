# LIBRARYDS — FICHA DE TAREA
# Consultas IA · la exportación de formatos no coincide con el resto de la aplicación (formatos y aspecto del desplegable)

Identificador: `CONSULTAS-EXPORTACION-001` · Estado final: **COMPLETADA**

## 1. Qué se pedía

«La exportación de formatos debe estar acorde con la del resto de pantallas de la aplicación, en formatos a exportar y visualmente, para todas las opciones de Consultas IA.»

## 2. Qué se hizo (resumen)

La exportación de Consultas IA usa el menú de formatos compartido con el resto de la aplicación, con todos los formatos. Verificado en el navegador.

## 3. Trazabilidad

- 19/11/2026: encargo recibido y archivado
- 19/11/2026: RESUELTO — el cuadro de Consultas IA usa el MISMO menú de formatos que las demás pantallas (`btn-menu-datos` + `abrirMenuFormatos`): PDF, HTML, PNG, DOCX, ODT, TXT, RTF y las de datos (CSV, XLSX, ODS). El desplegable propio se quita y el enganche es compartido
- 19/11/2026: VERIFICADO en el navegador: el menú se abre con las dos secciones y los formatos reales; «RESULTADO EXPORTADO» pasa al i18n y las constantes muertas se quitan
- 19/11/2026: pruebas de frontend 0 fallos (consultas_layout, correo_admin)
- 19/11/2026: DESPLEGADA y verificada en produccion (v3.20.14 y v3.20.15)

## 4. Criterios de aceptación

- Los formatos ofrecidos son los mismos que en el resto de pantallas
- El desplegable se ve igual que en el resto (mismo estilo, mismo «Selecciona un formato…»)
- Vale para TODAS las opciones de Consultas IA (texto, imagen, mejorar imagen…)
- Exportar genera el fichero en el formato elegido, no solo lo simula

---
*Ficha generada el 19/11/2026 a partir del registro de la tarea en `cola.json`.
El relato completo de cada sesión queda en `CHANGELOG.md` y `PROGRESO.md`.*
