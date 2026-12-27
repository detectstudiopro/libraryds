# PENDIENTES — LibraryDS

Actualizado el 27/12/2026.

## Pagaments 4.5.7 (27/12/2026)
LibraryDS Pro 15 €/365 dies pujat amb botó «Pagar»/«Pay» ca/es/en
(targeta/PayPal a la pàgina de pagament). Pendent: webhook d'activació
automàtica (ara manual en rebre l'avís), revisió legal/fiscal
(termes, reemborsaments, IVA) i veredicte iPhone d'Albert.
Detall a `docs/PAGAMENTS.md`.

## ✅ Resuelto el 26/12/2026 — código 4.5.0 sincronizado

El código de producción 4.5.0 (antes solo en la VPS, repo en 3.23.4) quedó
sincronizado en GitHub sin secretos ni datos de usuarios. Excluidos:
`venv/`, modelos Argos, subidas/cuarentena, estado de usuarios
(`backend/*.json`, `backend/secrets/`, `backend/clave_nvidia.py`), copias
`.bak*`, `resultados-ocr/` y `morpheus_src/` (terceros, 44 MB; el motor
clásico lo referencia en la VPS, no estaba en el repo). Binarios de
`frontend/vendor/`, imágenes, fuentes y léxicos `.gz`: ya estaban en el
repo y sin cambios en 4.x. Norma desde el 26/12/2026: todo cambio se
documenta en GitHub, errores incluidos; ningún despliegue se cierra sin
documentación actualizada y verificada.

## Sin verificar / conocido flojo (producción 4.5.0)

1. **Traducción es↔ca local arreglada en v4.5.6 (26/12/2026).**
   Apertium spa-cat en la VPS (Debian, 0 €) como segundo motor:
   ya no cae a MyMemory con cuota cuando NVIDIA da 403. Reprueba
   en producción: castellano antiguo 0,73 s con «mercès» y sin
   duplicaciones, moderno con diálogo 0,67 s (las palabras con
   error de acento del original quedan sin traducir y se avisan:
   7), lluvia 0,60 s, y ca→es con anglicismos 0,63 s (29
   traducidos por su equivalente). Aviso de degradación limpio,
   sin JSON del proveedor. Pendiente: juicio de Albert, libro
   entero, y la clave NVIDIA en 403 (`llm_disponible` sigue
   diciendo `true`). Detalle en
   `docs/2026-12-26-TRADUCCIO-ES-CA-PROVA.md`.
2. **Ribbon móvil cortado.** En móvil el ribbon se desplaza lateralmente y
   la navegación de paneles queda cortada a la derecha. Pendiente el juicio
   visual en producción (semáforo, iconos, mapa, ribbon).
3. ~~LanguageTool: problemas de la prueba real~~ Arreglado en v4.5.3
   (26/12/2026): 33/33 del inventario, en frío también, texto
   corregido aplica LanguageTool sin falsos que dañen. Detalle en
   `docs/2026-12-26-CORRECTOR-PROVA-REAL.md`.
4. **OCR mejorado en v4.5.1; verificar en producción.** Foto gótica real:
   54 % → 85,0 % local (113/133); impreso normal 100 %; letra a mano real
   («Vacances») solo 27,8 % en local — su vía es el OCR profundo con
   visión, pendiente de probar en producción. Vía de navegador sin
   verificar.
5. Juicio visual general de 4.4.0/4.5.0 en producción, pendiente.
6. ~~Corrector àrab: no suportat i fals net en automàtic~~ Arreglat
   en v4.5.4 (26/12/2026): detecció per alfabet, regles locals
   fuṣḥā de criteri estricte, LanguageTool àrab filtrat, avís honest
   per a qualsevol alfabet no llatí sense regles. Mateix text:
   58 marques / 52 canvis; castellà sense regressió (33/33).
   Detalle en `docs/2026-12-26-CORRECTOR-PROVA-REAL.md`. Queda
   parcial per disseny: sense analitzador morfològic, hamza fora de
   llista i concordances llunyanes no es marquen.

7. ✅ **Corrector groenlandès (kl) i llatí no suportat: resolt en
   v4.5.5 (26/12/2026).** Abans (4.5.4): confiança 0, cau a
   castellà «completa», 26/26 marcades, 8 canvis que danyaven.
   Ara: idioma «desconocido» amb avís honest, només universals
   com a suggeriment, 0 marques / 0 canvis / text intacte;
   castellà 33/33 i àrab 58/52 sense regressió. Detalle en
   `docs/2026-12-26-CORRECTOR-PROVA-REAL.md`.

## Documentado como hecho en 4.1.0–4.5.0 (ver CHANGELOG)

- 4.1.0: verdad de análisis verificada con epub real + textos es/ca/en.
- 4.2.0–4.3.0: Escritor se auto-rellena desde el manuscrito con evidencia
  exacta, editable, nada sin aceptación; asesor lista incoherencias con
  corrección exacta; salida editorial.
- 4.4.0: semáforo nunca solo color (icono + texto + forma/borde), iconos
  propios, mapa de universo editable.
- 4.5.0: PDF en la interfaz (estructural, no edita texto de página) y
  recomendaciones opt-in desactivadas por defecto.
