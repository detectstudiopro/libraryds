# LIBRARYDS — SIGUIENTE TAREA DE ESTUDIO: NO AI SLOP EN LA PESTAÑA ESCRITOR

## 1. ESTADO

**PENDIENTE — solo estudio y diseño. NO implementar todavía.**

Registrada el 14/11/2026 (misión de cierre de credenciales y continuidad,
v3.17.1). No modifica el comportamiento actual de Escritor.

## 2. ANTECEDENTE YA CONSEGUIDO (no repetir)

La capa de calidad «No AI Slop» está **integrada y verificada** en la pestaña
**Análisis IA** (`POST /analyze-ia`, `backend/calidad_ia.py`):

- cero referencias de red (coste IA cero, sin proveedores);
- cifras del análisis intactas; campos nunca vacíos;
- matiza (no endurece) las afirmaciones que el documento no respalda;
- es/ca/en con paridad estricta de las 1100 claves;
- degradación segura comprobada en vivo (`revisado: false` y el informe
  original se presenta igual);
- informe conservado sin cambios cuando no hay mejoras;
- `pruebas_calidad_ia.py` 36/36 · `pruebas_frontend/calidad_ia.js` 12/12.

## 3. OBJETIVO DEL ESTUDIO

Ampliar los **mismos principios** a los textos que genera la pestaña
**Escritor** (análisis, continuidad, notas de ayuda), **reutilizando el núcleo
común ya desarrollado** y adaptando los criterios a la escritura literaria.

## 4. LO QUE DEBE ESTUDIARSE (no implementar)

1. Qué textos genera hoy Escritor y en qué idioma (es/ca/en), y a qué
   usuario llega cada uno.
2. Cómo reutilizar `backend/calidad_ia.py` sin duplicar el motor: parámetros
   por contexto (análisis de autoría vs. análisis literario) y sin un segundo
   motor de calidad.
3. Criterios literarios propios que NO deben confundirse con los de autoría:
   repeticiones deliberadas con función, voces de personaje, diálogo,
   ritmo y recursos retóricos. La capa **no debe uniformar la voz** ni
   penalizar recursos literarios válidos.
4. Límites: no modificar el manuscrito ni el contenido del usuario; solo los
   textos que la aplicación genera como análisis o sugerencia.
5. Degradación: si la capa falla, el texto original se presenta sin cambios.
6. Pruebas a diseñar: informes literarios correctos, genéricos, superficiales
   y conclusiones no fundamentadas; conservación de información válida.

## 5. RIESGOS A CONTROLAR

- Perjudicar el análisis existente o sus puntuaciones (prohibido).
- Introducir coste de IA (la capa debe seguir siendo local).
- Uniformar los informes hasta hacerlos impersonales.
- Duplicar el motor de calidad en lugar de reutilizarlo.

## 6. CRITERIOS DE ACEPTACIÓN (para cuando se autorice)

- Núcleo común reutilizado, no duplicado.
- Criterios literarios documentados y probados con textos reales.
- Comportamiento con modo privado correcto (sin motores IA).
- Pruebas específicas en verde y regresión completa sin cambios.
- Documentación (CHANGELOG, DOCUMENTACIÓN TÉCNICA, seguimiento).

## 7. PRODUCCIÓN

No desplegar ni transferir sin autorización expresa. Producción permanece en
v3.15.5.