# LIBRARYDS — FICHA DE TAREA
# Consultas IA · los avisos de configuración del administrador no deben salirle al usuario

Identificador: `CONSULTAS-AVISO-CONFIG-USUARIO-001` · Estado: **COMPLETADA**

## 1. Qué se pedía

«Y al usuario no le debe salir este mensaje, que es de configuración del administrador.» (visto: el aviso de «Restaurar + color» explicaba la ruta de administración a un usuario normal).

## 2. Qué se ha hecho

Los avisos de configuración son solo para el administrador. Un usuario normal recibe un aviso claro y en su idioma, sin rutas de administración.

## 3. Trazabilidad

- 19/11/2026: encargo recibido y archivado, con las capturas del propietario
- Visto por el propietario: «Y al usuario, no le debe salir este mensaje, que es de configuración del administrador» (captura: «Colorear una foto… Actívala en Administración → Proveedores de IA…»).
- 19/11/2026: RESUELTO y comprobado con pruebas (51/51 en servicios externos)
- 19/11/2026: DESPLEGADA y verificada en produccion (v3.20.17): /health → 3.20.17 y correo real con el asunto en catalan

## 4. Criterios de aceptación

- Un usuario Free/Pro nunca ve instrucciones de administración («actívalo en Administración…»)
- En su lugar ve un aviso claro y en su idioma: la función no está disponible ahora
- El administrador sí ve el motivo técnico y cómo activarlo
- Comprobado con una cuenta normal y con el administrador

---
*Ficha generada el 20/11/2026 a partir del registro de la tarea en `cola.json`.
El relato completo de cada sesión queda en `CHANGELOG.md` y `PROGRESO.md`.*
