# Auditoría v2.6.0 — correcciones sobre el documento de referencia

Documento de referencia: `DetectStudio_documento_prueba_20_paginas.docx`
(sintético, 20 capítulos, 11 909 caracteres, 1 872 palabras, 6 palabras
duplicadas, 6 frases repetidas, 2 «extraño extraño»). Se ha copiado en modo
lectura desde los uploads del proyecto a `/tmp/lds_ref/` para las pruebas; el
texto **no se ha modificado**: las repeticiones que contiene son intencionadas
y el sistema debe detectarlas.

Total de pruebas: **434/434** en 7 baterías (se añade
`backend/pruebas_auditoria_v2515.py`, 28 comprobaciones específicas).

---

## 1. «Borrar documento» dejaba residuos — CORREGIDO

**Síntoma.** Tras borrar, el selector decía «Ningún archivo cargado» y el editor
quedaba vacío, pero seguía visible «Idioma: Español (74,4 % · Català 9,8 % ·
Francés 6,2 %)».

**Causa.** La detección de idioma del panel Documento (Bloque C) se pinta en
`#lib-idioma-documento` desde `actualizarIdiomaDocumento()`, pero
`limpiarResultadosAnalisis()` no la vaciaba: el borrado limpiaba el editor, el
nombre y los resultados de análisis, no ese estado derivado.

**Corrección.** `limpiarResultadosAnalisis()` cancela el temporizador, vacía y
oculta `#lib-idioma-documento`, y devuelve `estadoApp.config.idiomaDocumento` a
«auto» (además de persistirlo).

**Verificado en navegador.** Tras borrar: editor vacío, «Ningún archivo
cargado», línea de idioma oculta y vacía, contador «Sin contenido todavía».

## 2. Integridad del manuscrito — CORREGIDO

**Síntoma.** En el visor del panel literario aparecían encabezados partidos
(«CapítuloCapítulo 1», «Capítulo 2 — La ») y un texto extraño al final.

**Causa.** El bucle que compone el manuscrito insertaba las anclas de capítulo
escribiendo `texto[pos:c.pos]` y asignando `pos = c.pos` sin comprobar que
`c.pos >= pos`. Cuando una ancla caía después de una marca resaltada ya
emitida, `pos` **retrocedía**: el texto entre ambas posiciones se volvía a
cortar y, en el documento de referencia, **se perdían 1 511 de 11 909
caracteres**.

**Corrección.** `frontend/script.js` compone ahora el manuscrito con emisión
**monótona**: los eventos (anclas y marcas) se ordenan por posición absoluta y
`pos` nunca retrocede. Una ancla que caiga dentro de una zona ya emitida se
guarda como pendiente y se escribe en la siguiente posición libre (la
navegación por capítulos sigue funcionando).

**Verificado.** Sobre el documento real: 11 909 caracteres originales →
**11 909 caracteres renderizados, texto idéntico carácter a carácter**, con las
20 anclas de capítulo presentes y sin encabezados partidos.

## 3. Detección de idioma: proporción real — CORREGIDO

**Síntoma.** El documento (100 % español) se informaba como «Español 74,4 % ·
Catalán 9,8 % · Francés 6,2 %».

**Causa demostrable.** Dos defectos encadenados:
1. Las palabras **compartidas** entre idiomas («de», «la», «que», «el», «un»…)
   se eliminaban del recuento porque no eran distintivas… pero el texto corto
   se quedaba sin señal y los porcentajes salían de sumar señales, no
   proporciones.
2. Al devolver las compartidas, cada idioma sumaba porwords ajenas: una cita
   densa en inglés llegaba a tener más señal que todo el texto español.

**Corrección** (`backend/idiomas.py`): el resultado se mide como
**proporción de palabras del documento**:
- cada fragmento se atribuye a un idioma (palabras compartidas = 1 punto
  débil, distintivas = 2/3, acentos propios = 6);
- los fragmentos **sin señal** (encabezados, líneas cortas) se atribuyen al
  idioma del documento, igual que el reparto por fragmentos;
- el predominante necesita **mayoría simple** de las palabras clasificadas; si
  hay empate real, no se inventa predominante;
- un idioma se declara «presente» a partir del **5 % de las palabras**.

**Resultado sobre el documento de referencia: `es` 100 %** (antes 74,4 %).
Sin falsos positivos: una palabra o una cita breve en otro idioma no crea un
idioma; una cita del 7 % del documento sí aparece. Rendimiento: 22 ms para
600 000 caracteres.

## 4. Recuentos literarios coherentes — CORREGIDO

**Síntoma.** El resumen decía «palabras duplicadas seguidas: 5», el análisis
final «6» y la lista mostraba 6; de las 6 frases repetidas solo se veían 4.

**Causa.** `cantidad_distinta()` contaba palabras **únicas** mientras el resto
del informe contaba **apariciones**; y el resumen recortaba las frases
repetidas a 4.

**Corrección.** Criterio único (**apariciones**) en todos los apartados, con las
palabras distintas entre paréntesis cuando difieren; se muestran **todas** las
frases repetidas; y la recomendación pasa de «casi siempre conviene
eliminarlas» a «pueden ser erratas, pero también una repetición intencionada
(énfasis, diálogo, leitmotiv): revísalas en su contexto».

Total de elementos marcados del documento de referencia: 331 (6 duplicados +
167 frecuencia + 158 repeticiones), desglosado por categoría y sin dobles
recuentos.

## 5. Autoría IA: narración, diálogo y estructura — CORREGIDO

**Síntoma.** «20 frases empiezan por «capítulo»», «2 por «—sí»» y 129 inicios
repetidos; 2 bloques para 20 capítulos.

**Causa.** El indicador tomaba la primera palabra de cada oración del texto
completo: los 20 encabezados de capítulo y las intervenciones de diálogo
contaban como arranques narrativos. Los bloques se dividían por **caracteres**
(límite fijo de 10 000), no por estructura narrativa.

**Corrección.** Nuevo `_segmentar_narrativo()` (narración / diálogo /
estructura). Los inicios repetidos se miden **solo sobre la narración** (87
frente a 129); los diálogos (70 intervenciones) y los encabezados (20) se
informan como evidencias propias, aclarando que no computan. Los bloques se
agrupan por **capítulos o párrafos hasta ~300 palabras**: 7 bloques de 209–283
palabras. La confianza y la categoría siguen presentándose como orientativas.

## 6. Escenas: qué es una escena — CORREGIDO

**Síntoma.** «81 escenas de diálogo» en un documento de 21 párrafos.

**Causa.** El contador de diálogo recorría las **líneas** del texto y cada una
con habla contaba como una escena.

**Corrección.** Criterio único para todas las categorías: **la escena es el
párrafo que contiene la señal**. El diálogo informa además
`intervenciones` (líneas de habla) y publica la definición usada. Resultado en
el documento de referencia: **9 escenas, 83 intervenciones**.

## 7. Estadísticas — SIN CAMBIOS (eran correctas)

Se han contrastado una a una con el documento real y coinciden: 1 824 palabras ·
11 909 caracteres · 21 párrafos · 224 frases · 9,1 minutos de lectura ·
8,14 palabras por frase · «dijo» 22, «todo» 18, «había» 18, «ahora» 15,
«casa» 15 · Clara 33, Andrea 26. **No se ha tocado ninguna cifra**: el algoritmo
de conteo ya era correcto.

## 8. Internacionalización: alcance real — LIMITACIÓN DOCUMENTADA

Traducido: toda la interfaz estática y los flujos de `script.js`/`auth.js`
(navegación, ribbon, paneles, diálogos, accesos, selector de idioma, avisos de
prueba, voz, selector de formatos, mensajes de error genéricos).

**No traducido (pendiente, requiere una decisión de arquitectura)**:
- Las **narraciones de análisis** que genera el backend (checklist editorial,
  evidencias, resúmenes y explicaciones de autoría y de métricas: son varios
  centenares de cadenas construidas en Python). Traducirlas exige pasar el
  idioma de interfaz al backend (`Accept-Language` o parámetro) o duplicar cada
  texto en un diccionario del servidor: es una pieza de trabajo propio, no un
  parche.
- Los mensajes de error del backend no genéricos (llegan tal cual los produce
  el servidor).

Trabajo relacionado pendiente: ponderaciones editoriales (ritmo 10/10 y
descripción 10/10 se derivan de estadísticas, no de valoración literaria) y la
distribución de escenas por categoría.

## 9. Pruebas

| Batería | Resultado |
|---|---|
| `pruebas_regresion` | 90/90 |
| `pruebas_aislamiento` | 50/50 |
| `pruebas_auth_oauth` | 91/91 |
| `pruebas_consolidacion` | 69/69 |
| `pruebas_free_trial` | 36/36 |
| `pruebas_i18n` | 70/70 |
| `pruebas_auditoria_v2515` (nueva) | 28/28 |
| **Total** | **434/434** |

Además, verificación en navegador real sobre el documento de referencia:
borrado completo, idioma 100 %, integral del manuscrito y detección por
proporción. **No se ha repetido ninguna batería superada sin motivo.**

## 10. Ficheros modificados

- `backend/idiomas.py` — detección por proporción de palabras, umbrales,
  docstring de criterio.
- `backend/app.py` — `_segmentar_narrativo`, `_dividir_bloques_texto` (por
  palabras/capítulos), inicios de frase sobre narración, evidencias de
  estructura y diálogo, recuento único por apariciones, escenas de diálogo por
  párrafo con `intervenciones` y `definicion_escena`.
- `frontend/script.js` — borrado limpia idioma y temporizador; manuscrito con
  emisión monótona.
- `backend/pruebas_auditoria_v2515.py` — batería nueva.

## 11. Recuperación

Copia previa: `versiones/pre_auditoria_20261103_225115` (846/846 hashes OK).
Copia posterior: `versiones/post_auditoria_*` (ver SHA256SUMS de la carpeta).
Rollback: restaurar esa carpeta sobre `backend/` y `frontend/` y recargar.

## 12. Producción

**No se ha desplegado nada.** Producción en **v2.5.16**. Espera autorización
expresa. Las pruebas en iPhone/Safari siguen pendientes para el usuario.
