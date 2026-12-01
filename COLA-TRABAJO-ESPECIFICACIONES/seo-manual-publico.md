# LIBRARYDS — TAREA PARA LA COLA
# El manual, como texto real para los buscadores

Identificador: `SEO-MANUAL-PUBLICO-001` · Prioridad: **2 · contenido que posicione**
Estado: **PENDIENTE** — parte de la misión de lanzamiento (`LANZAMIENTO-CAMPANA-001`).

## 0. Qué se pide

El propietario quiere que LibraryDS aparezca en buscadores, **sobre todo como
detector de IA** y después como traductor, creador y analista literario y
corrector. El manual es el mejor contenido público que tiene la app: hoy no
sirve para posicionar porque no se ve.

## 1. Lo medido (20/11/2026, producción)

- `/manual/index.html` responde 200 y es público: bien.
- Pero **todo el texto de los capítulos lo escribe el JavaScript**
  (`frontend/manual/dic_manual.js`): el HTML solo deja **31 caracteres**
  («LibraryDS — Manual 📚 · ES CA EN»). Google no indexa prácticamente nada.
- El manual tiene **14 capítulos** con texto útil y en tres idiomas.

## 2. Qué hacer

- Que los capítulos salgan en el **HTML** (o una portada pública que sí los
  tenga), manteniendo el manual tal cual funciona hoy (idiomas, buscador,
  impresión).
- Que cada capítulo use las palabras por las que se busca cada función
  (detector de IA / autoría con IA, traductor, análisis literario, corrector),
  sin forzar: el manual ya describe lo que la app hace.
- Ojo: el manual es **público** (no hace falta cuenta): no debe filtrar nada
  privado. Revisar que no metas datos de usuario ni capturas con datos reales.

## 3. Criterios de aceptación

- Ver el código fuente del manual y encontrar el texto de los capítulos, no un
  objeto de JavaScript.
- Las tres versiones (es/ca/en) siguen funcionando.
- `/manual/` sigue dando 200 sin sesión y sin enseñar nada privado.
- El sitemap incluye el manual.

---

## Hecho el 21/11/2026 — v3.20.22 (solo local, sin desplegar)

Causa raíz y solución en `versiones/SEO-MANUAL-PUBLICO-001/INFORME.md`.
Resumen de los cambios reales:

| Problema medido | Causa raíz | Corrección aplicada (local) |
|---|---|---|
| El manual no se descubría | el único acceso era `<button onclick="window.open(...)">`) sin `href`, y estaba detrás de la pantalla de acceso | `<a href="manual/index.html" target="_blank" rel="noopener">` en el ribbon **y** en el pie de la portada (visible sin sesión) |
| 31 caracteres de texto | los 135 `data-mk` estaban vacíos y los rellenaba el JS con `dic_manual.js` | pre-render idempotente (`herramientas/manual_pre_render.py`): texto + índice de 20 capítulos + título + descripción |
| — | — | `backend/pruebas_manual.py`: 10 → 21 comprobaciones (6 fallan con el manual antiguo) |

Criterios de aceptación, en local: el código fuente del manual tiene el texto
(15.839 caracteres), las tres versiones siguen funcionando (probado ES/CA/EN),
`/manual/` da 200 sin sesión y sin enseñar nada privado, y el sitemap **no se ha
tocado** (ya incluye `/manual/index.html` desde v3.20.21).
