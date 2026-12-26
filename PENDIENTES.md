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
3. **LanguageTool verificado en vivo el 26/12/2026** (producción 4.5.2,
   texto real con inventario de referencia del autor de 33 incidencias;
   detalle en `docs/2026-12-26-CORRECTOR-PROVA-REAL.md`): en caliente
   detecta 25/33 (recall 76 %) entre LanguageTool (23/33) y motor local
   (añade los «cómo» indirectos); 42 marcas en total, precisión real
   32/41 únicas (78 %) contando 7 errores genuinos fuera de inventario.
   Problemas reales pendientes de corregir: (a) en frío LanguageTool
   supera el timeout de 2 s por fragmento y la revisión se queda solo
   con el motor local (9/33, 27 %, con aviso visible); (b) el texto
   corregido automático NO aplica los aciertos de LanguageTool y sí
   aplica falsos positivos locales que dañan el texto (4 «»» insertados
   en citas «…» correctas, «registro»→«registró», borrado de
   «mentira, una» por repetición anafórica, «es»→«son»); (c) 8
   incidencias no detectadas (dejo/dejó, quien, que ocurrió, «debía de
   hacer», «Se acercó la fotografía», dos fragmentos y el punto tras
   «?.»). Producción no modificada en la prueba.
4. **OCR mejorado en v4.5.1; verificar en producción.** Foto gótica real:
   54 % → 85,0 % local (113/133); impreso normal 100 %; letra a mano real
   («Vacances») solo 27,8 % en local — su vía es el OCR profundo con
   visión, pendiente de probar en producción. Vía de navegador sin
   verificar.
5. Juicio visual general de 4.4.0/4.5.0 en producción, pendiente.

## Documentado como hecho en 4.1.0–4.5.0 (ver CHANGELOG)

- 4.1.0: verdad de análisis verificada con epub real + textos es/ca/en.
- 4.2.0–4.3.0: Escritor se auto-rellena desde el manuscrito con evidencia
  exacta, editable, nada sin aceptación; asesor lista incoherencias con
  corrección exacta; salida editorial.
- 4.4.0: semáforo nunca solo color (icono + texto + forma/borde), iconos
  propios, mapa de universo editable.
- 4.5.0: PDF en la interfaz (estructural, no edita texto de página) y
  recomendaciones opt-in desactivadas por defecto.
