# PENDIENTES — LibraryDS

Actualizado el 26/12/2026. Solo documentación: este fichero no cambia código
ni producción.

## 🔴 CRÍTICO — El código 4.x no está en GitHub

- Producción: **4.5.0** (prueba controlada desde el 23/12/2026).
- Este repositorio: **3.23.4** (`version.txt` = `3.23.4`; último commit de
  código el 2/12/2026).
- Las versiones 4.1.0–4.5.0 se desplegaron por `scp` directamente a la VPS.
  **Su código no está en GitHub.**
- **Si se pierde la VPS, GitHub no tiene la aplicación actual**: solo habría
  el código 3.23.4 y esta documentación.
- Pendiente: sincronizar el código 4.x limpio —**sin secretos ni datos de
  usuarios**— verificando antes el árbol de producción (qué entra, qué se
  excluye: secretos, datos, subidas, modelos, copias). Hasta que eso se
  haga, `version.txt` se deja en 3.23.4 a propósito: subirlo a 4.5.0
  mentiría sobre el código presente en el repo.
- En la tarea que creó este fichero **no** se subió código de producción,
  solo documentación (README, CHANGELOG, PENDIENTES).

## Sin verificar / conocido flojo (producción 4.5.0)

1. **Traducción es→ca: falla en la muestra.** En la prueba con motor real
   (muestra sintética, 23/12/2026) el par es→ca produjo un error real
   (mezcla de castellano y gerundio) y fue el par más flojo. **No está
   verificada con un libro entero** ni a juicio del autor con motor real.
   No presentarla como resuelta.
2. **Ribbon móvil cortado.** En móvil el ribbon se desplaza lateralmente y
   la navegación de paneles queda cortada a la derecha. Pendiente el juicio
   visual en producción (semáforo, iconos, mapa, ribbon).
3. **LanguageTool en vivo sin verificar** en producción.
4. **OCR en vivo sin verificar** en producción (incluida la vía de navegador).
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
