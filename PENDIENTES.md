# PENDIENTES — LibraryDS

Actualizado el 26/12/2026. Solo documentación: este fichero no cambia código
ni producción.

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

1. **Traducción es→ca: falla en la muestra.** En la prueba con motor real
   (muestra sintética, 23/12/2026) el par es→ca produjo un error real
   (mezcla de castellano y gerundio) y fue el par más flojo. **No está
   verificada con un libro entero** ni a juicio del autor con motor real.
   No presentarla como resuelta.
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

7. **Corrector groenlandès (kl) i llatí no suportat: fals positiu
   total en automàtic.** Text correcte de 26 paraules (26/12/2026,
   producció 4.5.4): detector confiança 0, cau a castellà
   «completa» sense avís, marca 26/26 paraules i el corregit danya
   8 (Nunaat→Nunca, Aamma→Gamma…). Explícit `kl` sí avisa i no
   marca res. Pendent: confiança 0 / idioma desconegut no ha de
   passar per castellà complet. Detalle en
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
