# LIBRARYDS — TAREA PARA LA COLA DE OPENCODE
# MEJORA INTEGRAL DEL ANÁLISIS LITERARIO CON IA Y REDISEÑO DE INTERFAZ

## 0. INSTRUCCIÓN PRIORITARIA: REGISTRAR EN LA COLA

Esta tarea debe incorporarse expresamente a la cola de trabajo de OpenCode.

**No es una simple nota, una sugerencia ni una tarea para recordar posteriormente. Es un trabajo que debe quedar registrado y pendiente de ejecución.**

Antes de continuar con otras tareas:

1. Examina cómo está organizada actualmente la cola de OpenCode.
2. Identifica el mecanismo real que utiliza para registrar tareas pendientes, dependencias y condiciones de ejecución.
3. Registra esta tarea con el título:

   `LIBRARYDS — Mejora integral del Análisis Literario con IA, herramientas y rediseño visual`

4. Déjala en estado **PENDIENTE / BLOQUEADA POR DEPENDENCIA** mientras Análisis Editorial siga en desarrollo.
5. Establece como dependencia obligatoria la finalización y estabilización de Análisis Editorial.
6. Comprueba que la tarea queda realmente guardada en la cola y que no desaparece al cerrar o recuperar la sesión.
7. Verifica que conserva íntegramente este encargo y sus criterios de aceptación.

No basta con escribir la tarea en un archivo de notas si OpenCode dispone de una cola operativa. Debes utilizar el mecanismo real de planificación y ejecución del proyecto.

Si la cola no admite dependencias automáticas, documenta el mecanismo persistente que permitirá detectar la finalización de Editorial y activar Literario sin perder la tarea.

**No empieces a implementar Análisis Literario mientras Análisis Editorial esté trabajando.**

## 1. CONDICIÓN DE INICIO AUTOMÁTICO

La tarea debe comenzar cuando se cumplan todas estas condiciones:

- Análisis Editorial ha terminado su desarrollo.
- Sus pruebas están ejecutadas y superadas.
- Se han corregido las incidencias pendientes de Editorial.
- La documentación está actualizada.
- La versión está estabilizada y recuperable.
- No quedan procesos activos de Editorial que puedan interferir con los cambios.

Cuando se cumplan estas condiciones:

1. Desbloquea Análisis Literario.
2. Inicia su ejecución desde la cola.
3. No esperes una nueva orden del usuario para comenzar.
4. Mantén la separación entre ambos módulos.
5. Si aparece una dependencia técnica real, resuélvela sin modificar el trabajo ya estabilizado de Editorial.

Mientras Editorial siga activo, puedes preparar el análisis de arquitectura y dependencias sin modificar archivos compartidos ni interferir con su ejecución.

Si la cola no permite iniciar automáticamente una tarea, deja documentado el mecanismo de activación y no simules que se ha iniciado.

## 2. OBJETIVO GENERAL

Transformar el Análisis Literario de LibraryDS en un sistema profesional que combine:

- Motor determinista de análisis lingüístico.
- Segunda capa de inteligencia contextual.
- Herramientas auxiliares cuando sean necesarias.
- Evidencias verificables del manuscrito.
- Recomendaciones literarias razonadas.
- Interfaz visual profesional.
- Funcionamiento completo en producción OuiHeberg.

No se trata de maquillar los resultados actuales ni de añadir excepciones aisladas. Hay que investigar las causas de los problemas y resolverlas desde su origen.

## 3. SEGUNDA CAPA DE INTELIGENCIA ARTIFICIAL

El Análisis Literario debe incorporar una capa de IA semejante a la que se está desarrollando en Análisis Editorial.

Primero, estudia cómo funciona realmente la capa de IA de Editorial:

- Proveedor y modelos utilizados.
- Arquitectura de llamadas.
- Procesamiento de documentos largos.
- Gestión de contexto.
- Extracción de evidencias.
- Límites y consumo de API.
- Gestión de errores.
- Reintentos y recuperación.
- Resultados estructurados.

Aprovecha las soluciones compatibles, pero implementa una capa propia para Análisis Literario.

La IA debe:

- Leer y comprender el manuscrito, no limitarse a contar palabras.
- Analizar capítulos individualmente y la obra en su conjunto.
- Comprender personajes, lugares, relaciones y evolución narrativa.
- Identificar patrones estilísticos y lingüísticos.
- Diferenciar repeticiones accidentales de recursos literarios deliberados.
- Analizar ritmo, coherencia, continuidad y estructura narrativa.
- Valorar la función de diálogos, descripciones y escenas.
- Detectar redundancias y monotonía cuando estén justificadas.
- Explicar el efecto de las elecciones lingüísticas.
- Proponer mejoras sin imponer un estilo uniforme.
- Justificar las conclusiones con fragmentos reales del manuscrito.
- Distinguir observaciones objetivas, interpretaciones y recomendaciones.
- No inventar personajes, acontecimientos, escenas ni citas.

### Procesamiento de manuscritos largos

No enviar fragmentos aislados a la IA perdiendo la continuidad narrativa.

Implementar, cuando sea necesario:

- Procesamiento por capítulos.
- Fragmentos solapados.
- Síntesis intermedias.
- Conservación de información de personajes y acontecimientos.
- Memoria contextual entre capítulos.
- Análisis global final.
- Verificación de evidencias contra el documento original.

La capa de IA debe aportar valor real y no limitarse a repetir las estadísticas del motor existente.

## 4. MOTOR DETERMINISTA Y CLASIFICACIÓN

Mantener las mediciones objetivas que funcionen, pero corregir las clasificaciones y su interpretación.

Incidencias detectadas en la prueba:

| Elemento | Categoría actual | Apariciones |
|---|---|---:|
| Clara | Frecuencia | 33 |
| Andrea | Frecuencia | 26 |
| diferente | Repeticiones | 11 |
| dijo | Frecuencia | 22 |
| Capítulo | Frecuencia | 20 |
| mucho mucho | Duplicados | 1 |
| extraño extraño | Duplicados | 2 |
| nada nada | Duplicados | 1 |

### Nombres propios y elementos estructurales

Reconocer nombres propios, personajes, lugares, títulos y encabezados.

No considerar automáticamente la frecuencia de un nombre de personaje como un problema estilístico.

Excluir los encabezados, índices y otros elementos estructurales de las estadísticas narrativas o mostrarlos en una categoría independiente.

### Frecuencias

Valorar conjuntamente:

- Extensión del manuscrito.
- Distribución de apariciones.
- Distancia entre apariciones.
- Contexto sintáctico.
- Función narrativa.
- Género literario.
- Uso de diálogos.
- Posible monotonía.
- Redundancia real.

No establecer umbrales absolutos que generen falsos positivos en manuscritos largos.

Utilizar densidad relativa, distribución y comparación con el conjunto del documento cuando sea apropiado.

### Duplicaciones y frases repetidas

Distinguir:

- Duplicaciones accidentales consecutivas.
- Repeticiones intencionadas.
- Repeticiones de palabras.
- Repeticiones de expresiones.
- Frases repetidas.
- Párrafos duplicados.

Mostrar las localizaciones exactas y los contextos necesarios.

No presentar una repetición deliberada como un error automáticamente.

### Indicadores

Revisar la coherencia entre:

- Elementos marcados.
- Frecuencias.
- Repeticiones.
- Duplicaciones consecutivas.
- Frases repetidas.
- Riqueza léxica.
- Legibilidad.

Evitar recuentos duplicados y explicar qué representa cada indicador.

No confundir legibilidad o diversidad léxica con calidad literaria.

## 5. PANEL DETALLE

El panel actual utiliza explicaciones genéricas prácticamente idénticas para todas las categorías.

Debe proporcionar información específica del elemento seleccionado:

- Categoría.
- Número de apariciones.
- Contextos completos y comprensibles.
- Capítulos y localizaciones exactas.
- Explicación de la detección.
- Motivo por el que merece o no merece revisión.
- Interpretación contextual de la IA.
- Recomendación editorial razonada.
- Nivel de confianza cuando corresponda.

No mostrar únicamente fragmentos como «…Clara…» o «…diferente…».

Cuando un elemento no constituya un problema, indicarlo expresamente.

El usuario debe poder entender por qué el motor ha señalado un elemento y decidir si desea modificarlo.

## 6. REDISEÑO COMPLETO DE LA INTERFAZ

Utilizar como referencia la captura del 10 de noviembre de 2026 disponible en la Biblioteca del usuario.

Problemas identificados:

1. Indicadores superiores demasiado comprimidos.
2. Manuscrito demasiado estrecho.
3. Gran espacio vacío en la parte derecha.
4. Panel Detalle demasiado estrecho.
5. Leyenda desproporcionada.
6. Distribución desequilibrada de los cuadros.
7. Jerarquía visual mejorable.
8. Referencias técnicas visibles, como `((6, 5))`, `((158, 12))` y `((167, 8))`.

### Distribución deseada

- Indicadores superiores equilibrados y uniformes.
- Manuscrito como elemento principal, aprovechando el ancho disponible.
- Panel Detalle suficientemente amplio.
- Leyenda proporcionada y bien integrada.
- Cuadros alineados y con dimensiones coherentes.
- Márgenes y espaciados uniformes.
- Tipografía legible.
- Colores coherentes entre resaltados y leyenda.
- Ausencia de elementos flotantes, solapados o desbordados.

En escritorio, aprovechar correctamente el espacio horizontal.

En móvil, reorganizar los cuadros verticalmente y asegurar que todos los controles sean utilizables.

Revisar la estructura de los contenedores, columnas, CSS y puntos de ruptura. No limitarse a introducir ajustes arbitrarios de anchura.

El rediseño debe abarcar todos los apartados del Análisis Literario, no solamente los tres cuadros visibles en la captura.

## 7. HERRAMIENTAS ADICIONALES

Tienes autorización para investigar, incorporar, instalar e integrar las herramientas adicionales que realmente necesite Análisis Literario.

No te limites a las herramientas actuales si impiden conseguir un resultado profesional.

Prioridades:

1. Herramientas gratuitas y de código abierto.
2. Proveedores y modelos ya configurados.
3. Dependencias ligeras y mantenibles.
4. Soluciones compatibles con OuiHeberg.
5. Arquitectura reproducible y documentada.

Puedes incorporar motores lingüísticos, herramientas de procesamiento, análisis contextual u otras dependencias si demuestras que aportan una mejora real.

Para cada herramienta:

- Comprobar licencia.
- Verificar compatibilidad.
- Integrarla realmente.
- Documentar su configuración.
- Probar su funcionamiento.
- Evitar instalaciones innecesarias.
- No dejar componentes instalados pero sin uso.

No contratar servicios ni generar costes nuevos sin autorización.

## 8. PRODUCCIÓN OUIHEBERG: REQUISITO OBLIGATORIO

El resultado debe funcionar realmente en el servidor de producción OuiHeberg.

No considerar terminado el trabajo porque funcione en el Mac.

Investigar las características reales del alojamiento y verificar:

- Sistema operativo y arquitectura.
- Compatibilidad de dependencias.
- Instalación reproducible.
- Persistencia después de reinicios.
- Rutas y permisos.
- Variables de entorno.
- Gestión segura de credenciales.
- Conectividad con proveedores de IA.
- Límites de memoria y CPU.
- Procesamiento de documentos largos.
- Tiempos de respuesta.
- Gestión de errores y reintentos.
- Recuperación ante indisponibilidad del proveedor.

La capa de IA debe utilizar credenciales seguras, sin incluir secretos en el código, registros o respuestas.

Si falla el proveedor de IA, el motor determinista debe seguir funcionando y comunicar qué partes no se han podido completar.

No presentar un análisis parcial como si fuera completo.

Preparar y ejecutar pruebas reales en el entorno de producción cuando se autorice el despliegue.

No dar por finalizado el trabajo con pruebas exclusivamente locales o simuladas.

## 9. IDIOMAS

Completar y verificar la traducción de toda la interfaz y resultados:

- Español.
- Catalán.
- Inglés.

Incluir indicadores, explicaciones, recomendaciones, resultados de IA, mensajes de error, estados vacíos y exportaciones.

Las citas del manuscrito deben conservar su idioma original.

El análisis debe respetar el idioma seleccionado para los resultados.

## 10. DOCUMENTO DE REFERENCIA Y PRUEBAS

Utilizar:

`DetectStudio_documento_prueba_errores_20_paginas.pdf`

Repetir el análisis y comparar los resultados.

Comprobar:

- Nombres propios.
- Frecuencias.
- Duplicaciones consecutivas.
- Frases y párrafos repetidos.
- Localización por capítulos.
- Calidad de los contextos.
- Coherencia de las interpretaciones.
- Utilidad de las recomendaciones.
- Falsos positivos.
- Falsos negativos conocidos.

La IA debe justificar sus conclusiones con evidencias verificables.

No adaptar el motor exclusivamente a este PDF. Las soluciones deben generalizar a novelas y manuscritos diferentes.

Realizar también pruebas con documentos de distintas longitudes, géneros y estructuras.

## 11. SEGURIDAD, VERSIONADO Y DOCUMENTACIÓN

Antes de modificar:

- Revisar la versión y arquitectura reales.
- Comprobar Git y los cambios pendientes.
- Identificar los archivos afectados.
- Crear una copia de seguridad verificable.
- Proteger el trabajo de otros agentes.
- Mantener separados desarrollo y producción.

Después:

- Ejecutar las pruebas existentes.
- Crear pruebas nuevas.
- Comprobar permisos Admin, Pro, Free e Invitado.
- Verificar aislamiento entre usuarios.
- Comprobar ausencia de regresiones.
- Actualizar la versión según el sistema existente.
- Documentar arquitectura, herramientas e instalación.
- Documentar configuración de producción.
- Preparar recuperación y reversión.

## 12. CRITERIOS DE FINALIZACIÓN

La tarea no puede marcarse como completada hasta demostrar:

1. Motor estadístico coherente.
2. Clasificaciones contextualizadas.
3. Segunda capa de IA operativa.
4. Análisis respaldados por evidencias.
5. Panel Detalle útil.
6. Interfaz reorganizada y equilibrada.
7. Diseño adaptable a escritorio y móvil.
8. Español, catalán e inglés completos.
9. Herramientas adicionales funcionales cuando sean necesarias.
10. Funcionamiento real verificado en OuiHeberg.
11. Pruebas satisfactorias con el documento de referencia y otros manuscritos.
12. Ausencia de regresiones en LibraryDS.
13. Documentación y procedimiento de recuperación actualizados.

No declarar éxito por terminar de escribir código ni por superar pruebas simuladas.

## 13. AUTONOMÍA DE EJECUCIÓN

Una vez desbloqueada la tarea por finalización de Análisis Editorial, trabaja de forma autónoma y continua.

Investiga, implementa, prueba, corrige y documenta todo lo que esté dentro del alcance.

No te detengas después de cada pequeña tarea para solicitar confirmación.

Detente únicamente ante:

- Credenciales o decisiones imprescindibles del usuario.
- Costes nuevos que requieran autorización.
- Riesgos destructivos.
- Necesidad de modificar producción sin autorización expresa.

No desplegar cambios ni reiniciar servicios de producción sin autorización expresa.

Puedes preparar el despliegue completo y dejarlo listo para autorización.

## 14. ESTADO Y SEGUIMIENTO EN LA COLA

Mantener actualizada la tarea en la cola durante todo su ciclo:

- Pendiente: registrada y esperando a Editorial.
- Desbloqueada: Editorial terminado y estabilizado.
- En ejecución: implementación activa.
- En pruebas: validación funcional y de producción.
- Pendiente de autorización: cuando solo falte permiso para producción.
- Completada: todos los criterios de aceptación demostrados.

No marcarla como completada si quedan tareas importantes pendientes.

Si OpenCode se cierra, se pierde una sesión o se interrumpe el trabajo, la tarea debe poder recuperarse con todo su contexto, avances, archivos modificados y próximos pasos.

Al finalizar, entregar un informe breve y verificable con versión, cambios, herramientas, pruebas, estado de OuiHeberg y pendientes reales.

---

**RESULTADO FINAL ESPERADO**

Análisis Literario debe convertirse en un sistema profesional que combine análisis objetivo e inteligencia contextual, con un diseño excelente y herramientas que funcionen realmente en producción OuiHeberg.

**ORDEN DE EJECUCIÓN: REGISTRAR AHORA EN LA COLA, MANTENER BLOQUEADA POR DEPENDENCIA DE ANÁLISIS EDITORIAL Y COMENZAR AUTOMÁTICAMENTE CUANDO EDITORIAL ESTÉ TERMINADO Y ESTABILIZADO.**
