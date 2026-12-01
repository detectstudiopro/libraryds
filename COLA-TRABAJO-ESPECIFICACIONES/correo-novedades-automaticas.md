# LIBRARYDS — FICHA DE TAREA
# Correo · envío automático de Novedades: botón activar/desactivar y cada cuántas novedades se lanza (anti-spam)

Identificador: `CORREO-NOVEDADES-AUTOMATICAS-001` · Estado: **PENDIENTE**

## 1. Qué se pedía

«Luego pondremos un botón de activar y desactivar, para que se envíen Novedades automáticamente y cada cuántas novedades se lanza, para que no le llenemos de spam el correo a los usuarios. Pero guárdalo para luego.»

## 2. Qué se ha hecho

(ver trazabilidad)

## 3. Trazabilidad

- 19/11/2026: encargo recibido y archivado, con el aviso explícito de guardarlo para luego

## 4. Criterios de aceptación

- Un interruptor en Administración para ACTIVAR o DESACTIVAR el envío automático
- Un ajuste «cada cuántas novedades se lanza» (por N versiones acumuladas o cada N días), para no llenar el correo
- Junto al interruptor se ve cuántas novedades hay acumuladas y cuándo tocaría el siguiente envío
- El envío respeta SIEMPRE las bajas y sale en el idioma de cada usuario
- Si el envío falla, queda registrado y se reintenta en la siguiente pasada
- Un botón «enviar ahora» para no esperar al umbral
- Comprobado en local con cuenta de prueba y verificado el umbral

---
*Ficha generada el 20/11/2026 a partir del registro de la tarea en `cola.json`.
El relato completo de cada sesión queda en `CHANGELOG.md` y `PROGRESO.md`.*
