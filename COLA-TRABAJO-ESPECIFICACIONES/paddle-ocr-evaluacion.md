# LIBRARYDS — TAREA PARA LA COLA DE OPENCODE
# Evaluación de PaddleOCR frente a Tesseract en el servidor real de OuiHeberg

Identificador: `PADDLE-OCR-EVAL-001` · Prioridad: **alta**
Estado: **PENDIENTE** — **NO INICIADA** por orden expresa del propietario.

## 0. INSTRUCCIÓN PRIORITARIA: NO INTERRUMPIR EL TRABAJO ACTUAL

Esta misión se registró el 17/11/2026 mientras estaba en ejecución otro encargo
(novedades v3.20.3 + panel «Consultes IA» v3.20.4: análisis pictórico,
distribución del panel y generadores de imagen).

Está **prohibido** abandonar, pausar, sustituir o reducir el encargo en
ejecución para empezar esta tarea. La primera actuación fue registrarla en la
cola persistente; después se vuelve al encargo actual y se continúa
exactamente donde se estaba.

Cuando el encargo actual esté completamente terminado, con sus verificaciones
cerradas y su informe final entregado, esta misión se recupera de la cola y se
**inicia sin esperar a que el propietario la recuerde**. No se marca terminada
hasta haber realizado las pruebas y entregado los resultados. Si la sesión
termina antes, se conserva su estado con instrucciones suficientes para
retomarla.

No simular que una tarea se ejecuta en segundo plano si no es así.

## 1. Objetivo

Evaluar directamente en el servidor real de LibraryDS en OuiHeberg si PaddleOCR
puede ofrecer mejores resultados que Tesseract **sin coste por uso y sin
necesitar GPU**. El objetivo es encontrar la mejor solución OCR gratuita,
funcional y sostenible para LibraryDS.

El entorno válido es el servidor real de OuiHeberg. **Prohibido** hacer pruebas
de rendimiento en el Mac del propietario.

## 2. Entorno de pruebas

Entorno conocido anteriormente (verificar al ejecutar, no dar por supuesto):

- 4 vCPU.
- 5 GB de RAM.
- Contenedor Linux con Python 3.13.
- Aplicación basada en Gunicorn.
- Sin GPU.

LibraryDS está en fase de pruebas y todavía no tiene usuarios.

## 3. Motores que se deben comparar

- **Tesseract**, como referencia gratuita actual.
- **PaddleOCR**, estudiando especialmente **PP-OCRv6 Small** si es compatible y
  está disponible para el entorno real.

Investigar las versiones estables, licencias, dependencias y compatibilidad
efectiva con Linux, arquitectura y Python disponibles en OuiHeberg. No
presuponer que una versión es compatible por aparecer en su documentación. Si
PP-OCRv6 no resulta viable, investigar una alternativa compatible de PaddleOCR
antes de descartar el motor.

No utilizar APIs de pago ni servicios externos que cobren por página o por
consumo.

## 4. Instalación aislada y protección de LibraryDS

Realizar las pruebas en un entorno aislado del funcionamiento actual:

- No sustituir Tesseract.
- No modificar el flujo OCR que utiliza actualmente la aplicación.
- No alterar las dependencias actuales de la aplicación.
- No cambiar el comando de arranque ni la configuración de Gunicorn.
- No reiniciar ni detener el servidor para facilitar las pruebas.
- No modificar el despliegue ni la configuración de producción.
- Realizar copias de seguridad antes de cualquier modificación persistente que
  lo requiera.

Un entorno virtual separa dependencias pero **no** aísla el consumo de RAM y
CPU: controlar el consumo real durante las pruebas y procesar los documentos de
forma secuencial, sin ejecuciones simultáneas innecesarias.

Si una instalación o prueba amenaza la estabilidad del servidor, detener esa
operación de forma segura, conservar los resultados obtenidos y buscar una
alternativa menos exigente.

## 5. Pruebas de calidad

Utilizar documentos de prueba representativos y, siempre que sea posible,
anonimizados. Incluir:

- Documentos escaneados en español.
- Documentos escaneados en catalán.
- PDFs con texto e imágenes.
- Fotografías de documentos.
- Escaneos de buena y mala calidad.
- Páginas inclinadas o giradas.
- Documentos con varias columnas.
- Tablas y estructuras complejas.
- Imágenes con resolución limitada.

Comparar ambos motores utilizando exactamente los mismos documentos.

No valorar únicamente si el OCR consigue extraer texto: comprobar también si
transcribe correctamente el contenido. Medir, cuando sea posible:

- CER y WER frente al texto de referencia.
- Palabras omitidas.
- Palabras inventadas.
- Errores de acentuación.
- Pérdida de párrafos y orden de lectura.
- Conservación de tablas y estructuras.
- Tiempo de procesamiento por página.
- Consumo máximo de RAM.
- Consumo de CPU.
- Espacio adicional necesario.

Si no existe un texto de referencia fiable para un documento, **no inventar
porcentajes de precisión**: realizar una evaluación cualitativa y explicar la
limitación.

## 6. Requisitos funcionales de LibraryDS

La solución OCR definitiva debe poder funcionar automáticamente en el servidor
y sin depender del Mac del propietario.

Debe poder detectar documentos escaneados o situaciones en las que la
extracción convencional de texto sea insuficiente.

El texto reconocido debe poder alimentar los módulos existentes de:
Corrección, Traducción, Análisis Literario y Análisis Editorial.

Conservarse siempre el documento original.

La solución debe ser gratuita, sin coste por página, sin intervención manual
del usuario y sin depender de que su ordenador esté encendido.

Tesseract y la extracción convencional deben seguir siendo compatibles con la
arquitectura existente durante esta evaluación.

## 7. Decisión final

Responder con datos:

1. Si PaddleOCR mejora realmente a Tesseract.
2. En qué tipos de documentos mejora y en cuáles no.
3. Si su consumo es asumible en OuiHeberg.
4. Si su velocidad permite utilizarlo en LibraryDS.
5. Si conviene Tesseract, PaddleOCR o una estrategia combinada.
6. Qué solución ofrece la mejor relación entre precisión, velocidad y consumo
   de recursos.

**No sustituir ni integrar todavía un nuevo motor en el flujo de usuarios.**
Esta misión debe concluir con una evaluación técnica y una recomendación
fundamentada para decidir el siguiente paso.

## 8. Documentación y cierre

- Guardar los resultados de las pruebas.
- Documentar versiones, dependencias y configuración utilizadas.
- Registrar los consumos medidos y los resultados comparativos.
- Documentar cómo reproducir las pruebas.
- Limpiar los archivos temporales y entornos de prueba que ya no sean
  necesarios, sin eliminar datos del proyecto.
- Comprobar que LibraryDS continúa funcionando correctamente.
- Actualizar la cola persistente y marcar la misión como completada únicamente
  cuando todo esté verificado.

Si se modifica código de la aplicación en una fase posterior autorizada, aplicar
el procedimiento habitual de versiones, pruebas, copias de seguridad y
documentación.

Entregar un informe final claro, con resultados reales y una recomendación
concreta.

## 9. Anexo · cómo se retoma (estado del 20/11/2026)

**Las tres vías de ejecución están cerradas y medidas**, no supuestas:

| Vía | Resultado |
|---|---|
| SSH | cerrado: `exec request failed on channel 0` (SFTP-only) |
| Consola de OuiPanel | carga registros de gunicorn pero **no ejecuta** (`echo hola` sin salida) |
| Tareas planificadas | solo nombre + frecuencia + los cinco campos del cron: **no hay campo de comando** |

Además, el servidor muestra **~0,21 GB de RAM**, muy por debajo de los 5 GB
que dice esta ficha: PaddleOCR no cabría aunque hubiera consola. Por eso la
misión está `BLOQUEADA_SIN_EJECUCION` con su informe de lo comprobable.

**Todo está listo para el día en que haya ejecución.** El script de medición,
seguro por diseño (no sustituye Tesseract, no toca el flujo OCR de la app, no
cambia Gunicorn, no reinicia nada, trabaja en `~/lds_paddle_eval` y se detiene
si el disco baja de un margen):

- original local: `backend/pruebas_paddle_ocr_servidor.py`
- copia ya subida y verificada por SHA-256 en el servidor: `~/eval_paddle.py`

Con consola o cron que funcione, una sola orden da los datos:

```
cd ~ && python3 -u eval_paddle.py
```

La salida se pega aquí y se completa el §5 (CER/WER, consumos, tiempos) y el §7
(decisión final) con números reales. Hasta entonces la misión **no** se marca
completada.
