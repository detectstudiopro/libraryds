# LIBRARYDS — FICHA DE TAREA
# Correo · el formato visual profesional: colores de la app, títulos en serif y superficie como papel envejecido

Identificador: `CORREO-FORMATO-PROFESIONAL-001` · Estado final: **COMPLETADA**

## 1. Qué se pedía

«Las plantillas con el formato profesional, ¿están hechas?» — la parte visual: colores de la app, papel envejecido, serif en los títulos, sans en el cuerpo.

## 2. Qué se hizo (resumen)

Formato profesional en produccion (v3.20.16): colores de la app, serif en los titulos, logo por URL, baja al final y vista previa visible. Correo real enviado y verificado.

## 3. Trazabilidad

- 19/11/2026: abierta a petición del propietario
- 19/11/2026: RESUELTO — el HTML usa los colores de la app (papel envejecido crema, tinta marrón, terracota), títulos en serif (Georgia, en todos los clientes) y cuerpo en sans; franja superior con el color de la marca, cinta «TALLER DE ESCRITURA», logo por URL pública y pie con la baja
- 19/11/2026: se quita el envoltorio de línea de quoted-printable: partía el enlace de baja (medido: algún cliente lo mostraría roto)
- 19/11/2026: VERIFICADO con correo real: el HTML sale en una línea, el logo y el enlace de la baja enteros, y las tres marcas de color presentes
- 19/11/2026: v3.20.16 empaquetado y subido (pendiente de reinicio)
- 19/11/2026: DESPLEGADA y verificada en produccion — correo de prueba real enviado a la cuenta del propietario con el asunto en catalan y el formato nuevo: «Enviat a 1 usuari(s)»

## 4. Criterios de aceptación

- El correo usa los colores de la app (papel envejecido crema, tinta marrón, terracota)
- Los títulos (LibraryDS y el asunto) en serif — la misma familia que la app
- El cuerpo en sans-serif, con el tamaño legible
- Se mantiene el logo por URL pública y el enlace de baja visible y traducido
- Probado enviando uno real a la cuenta del propietario

---
*Ficha generada el 19/11/2026 a partir del registro de la tarea en `cola.json`.
El relato completo de cada sesión queda en `CHANGELOG.md` y `PROGRESO.md`.*
