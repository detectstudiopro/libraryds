# CONTINUACIÓN OBLIGATORIA DEL MEGAPROMPT MAESTRO DE LIBRARYDS — FASE 4: ANÁLISIS EDITORIAL

## ORDEN DE PRIORIDAD MÁXIMA

Debes retomar inmediatamente el trabajo en el punto exacto en el que quedó el megaprompt maestro original de LibraryDS.

La fase de OCR v3.9.0 se ha entregado, pero eso NO significa que el trabajo de Análisis Editorial esté terminado.

**Tu siguiente tarea obligatoria es completar íntegramente el encargo original de ANÁLISIS EDITORIAL.**

No empieces otro proyecto, no vuelvas a investigar lo que ya está resuelto, no repitas el trabajo de OCR y no te detengas a entregar un informe parcial.

---

# 1. RECUPERAR EL MEGAPROMPT ORIGINAL

Antes de modificar código:

1. Busca en el historial de esta conversación y en los archivos, documentos, notas y registros de trabajo el megaprompt maestro original que recibiste.
2. Recupera especialmente su fase 4, dedicada a Análisis Editorial, y todos sus requisitos ED-01 a ED-29.
3. Recupera también las decisiones técnicas, los documentos de prueba, los ejemplos de errores, los criterios de aceptación y las instrucciones que acompañaban a esa fase.
4. Si encuentras el texto original completo, consérvalo íntegramente y úsalo como especificación vinculante. No lo sustituyas por este resumen.
5. Si el texto original no está disponible, reconstruye la especificación utilizando todos los requisitos que se enumeran a continuación y deja constancia de qué partes no has podido recuperar literalmente.
6. Incorpora el megaprompt original recuperado al documento de trabajo de Editorial, sin eliminar ni resumir sus requisitos.
7. Compara uno por uno los requisitos originales con el estado actual del código y con el informe OCR v3.9.0.

No declares cumplida ninguna tarea por el simple hecho de que aparezca mencionada en un informe. Debes localizar su implementación y aportar pruebas.

# 2. ESTADO QUE DEBES CONSERVAR

El trabajo de OCR se ha entregado como v3.9.0.

El informe indica, entre otras cosas:

- Orquestador OCR multimotor.
- Tesseract, RapidOCR, NVIDIA Step 5 y OpenCV.
- Reconstrucción espacial de regiones, líneas, columnas y párrafos.
- Persistencia de resultados parciales y progreso.
- Integración del texto reconocido con Corrección, Traducción, Análisis Literario y Análisis Editorial.
- Tres defectos editoriales corregidos y 78 comprobaciones nuevas.
- 923 comprobaciones superadas y tres fallos anteriores identificados.
- Pruebas con imágenes y documentos de distinta naturaleza.

Este trabajo debe conservarse.

**No rehagas el OCR, no elimines sus capacidades, no regreses a versiones anteriores y no introduzcas regresiones.**

Comprueba que Editorial recibe correctamente el texto OCR cuando corresponde, pero no utilices esta tarea como excusa para modificar los otros módulos.

El hecho de que el OCR permita enviar un documento a Editorial no demuestra que el motor editorial sea profesional ni que cumpla el megaprompt.

# 3. LÍMITES ESTRICTOS DEL ENCARGO

Trabaja exclusivamente en **Análisis Editorial de LibraryDS**.

No modifiques:

- Corrección.
- Traducción.
- Análisis Literario.
- El funcionamiento general del OCR v3.9.0, salvo que descubras un bloqueo imprescindible para que Editorial reciba correctamente su texto. En ese caso, documenta el problema y limita el cambio a la integración estrictamente necesaria.
- Autenticación, usuarios, permisos, almacenamiento, exportación u otras funciones ajenas a Editorial.
- Producción.

La interfaz de Análisis Editorial debe permanecer exactamente igual: misma distribución, pestañas, controles, botones, estructura visual y experiencia de usuario.

El trabajo consiste en mejorar el motor, la comprensión documental, los análisis, los resultados, las puntuaciones y su fiabilidad. No rediseñes la interfaz.

Trabaja y prueba en el entorno local. No despliegues, transfieras ni reinicies producción sin autorización expresa.

# 4. OBJETIVO DE CALIDAD

El objetivo es conseguir una fiabilidad editorial real del 95–98 %, siempre que las pruebas permitan demostrarla.

No basta con producir más texto, más indicadores o más puntuaciones.

El motor debe comportarse como un editor profesional que ha leído y comprendido el manuscrito completo antes de emitir valoraciones.

Debe entender:

- Qué sucede en la obra.
- Quiénes son los personajes.
- Qué relaciones mantienen.
- Qué sabe cada personaje y cuándo lo sabe.
- Dónde y cuándo sucede cada escena.
- Cómo evoluciona la historia.
- Qué función cumple cada capítulo.
- Qué intención tiene cada diálogo.
- Qué repeticiones son deliberadas.
- Qué elementos son errores reales.
- Qué decisiones son recursos narrativos válidos.

Debe distinguir entre un defecto real y una elección estilística.

No inventes problemas para completar apartados ni presentes como certezas conclusiones que no estén respaldadas por el manuscrito.

# 5. LOS 29 REQUISITOS EDITORIALES ORIGINALES

Recupera las definiciones literales ED-01 a ED-29 del megaprompt original. La siguiente relación recoge los requisitos que debes comprobar y completar; no sustituye el texto original cuando este pueda recuperarse.

## ED-01 a ED-10: comprensión y coherencia del manuscrito

**ED-01. Cronología.** Reconstruir la secuencia temporal real de la obra. Detectar contradicciones cronológicas auténticas, no penalizar la ausencia de fechas o marcadores temporales cuando la narración no los necesita.

**ED-02. Coherencia espacial.** Comprender los espacios, desplazamientos, ubicaciones y cambios de escenario. Detectar incompatibilidades espaciales reales y no inventarlas por falta de referencias explícitas.

**ED-03. Repeticiones contextuales.** Diferenciar repeticiones involuntarias de repeticiones deliberadas, recursos estilísticos, motivos narrativos, énfasis y evolución temática. No limitarse a contar palabras repetidas.

**ED-04. Diálogos.** Analizar diálogos en su contexto, coherencia, naturalidad, función narrativa y adecuación a la personalidad de cada interlocutor.

**ED-05. Escenas.** Identificar escenas reales y sus límites. No confundir capítulos, párrafos o bloques de texto con escenas.

**ED-06. Personajes.** Identificar personajes, rasgos, relaciones, motivaciones, evolución y coherencia de sus comportamientos.

**ED-07. Estructura.** Reconocer capítulos, escenas, secuencias, planteamiento, desarrollo, clímax, desenlace y función estructural de cada parte.

**ED-08. Puntuación y valoración global.** Garantizar que las puntuaciones reflejan la calidad real del manuscrito y no indicadores superficiales, cantidades arbitrarias o patrones simplificados.

**ED-09. Frases y estructuras repetidas.** Detectar repeticiones de frases, construcciones y recursos, valorando su efecto y contexto. No considerar automáticamente un defecto toda repetición.

**ED-10. Terminología interna y traducciones.** No mostrar al usuario nombres de variables, claves internas, identificadores técnicos, etiquetas sin traducir ni mensajes de desarrollo. Todos los textos visibles deben estar correctamente traducidos.

## ED-11 a ED-20: profundidad narrativa y valoración

**ED-11. Estructura de capítulos.** Reconocer correctamente la estructura real, incluidos manuscritos de seis capítulos o de veinte capítulos. No inventar capítulos ni alterar sus límites.

**ED-12. Marcadores temporales y espaciales.** No penalizar la falta de marcadores explícitos cuando la continuidad se comprende mediante el contexto narrativo.

**ED-13. Evolución de personajes.** Analizar los rasgos, motivaciones, relaciones, cambios y evolución de los personajes a lo largo de toda la obra, no únicamente en fragmentos aislados.

**ED-14. Descripción.** Valorar las descripciones técnicas, ambientales, físicas, psicológicas y emocionales atendiendo a su función narrativa, precisión y adecuación.

**ED-15. Acción, drama y tensión.** Reconocer escenas de acción, conflicto, suspense, tensión y dramatismo aunque no contengan palabras clave evidentes.

**ED-16. Humor.** No sobredimensionar ni penalizar el humor. Distinguir humor intencionado, ironía, sarcasmo, comicidad y cambios de registro.

**ED-17. Repetición deliberada.** Identificar reiteraciones que cumplen una función narrativa, emocional, simbólica o estilística y no tratarlas como defectos automáticos.

**ED-18. Valoración global.** Elaborar una valoración profunda, coherente y justificada de la obra completa. No emitir conclusiones superficiales basadas en recuentos o fragmentos.

**ED-19. Traducciones completas.** Traducir todos los resultados, explicaciones, indicadores, recomendaciones, títulos y mensajes de Editorial a los idiomas disponibles. No dejar partes en español al seleccionar catalán, gallego, euskera o cualquier otro idioma soportado.

**ED-20. Comprensión previa.** Antes de valorar, comprender el manuscrito completo, sus capítulos, párrafos, escenas, diálogos, personajes y contexto. No analizarlo como una colección de fragmentos independientes.

## ED-21 a ED-29: controles de coherencia y calidad editorial

Recupera sus definiciones literales del megaprompt original y comprueba cada una individualmente.

Como mínimo, deben quedar cubiertos estos ámbitos:

**ED-21. Estructura real:** capítulos, escenas, secuencias y límites documentales.

**ED-22. Cronología:** continuidad temporal, acontecimientos y orden narrativo.

**ED-23. Espacialidad:** continuidad de lugares, desplazamientos y posiciones.

**ED-24. Personajes:** identidad, relaciones, presencia, conocimiento, motivaciones y evolución.

**ED-25. Diálogos:** atribución correcta, voces diferenciadas, coherencia y naturalidad.

**ED-26. Escenas:** función, transición, ritmo, conflicto y continuidad.

**ED-27. Repeticiones:** distinción entre reiteración defectuosa y recurso intencionado.

**ED-28. Puntuaciones:** justificación de las valoraciones con evidencias reales del texto.

**ED-29. Presentación:** eliminación de claves internas, mensajes técnicos y contenido sin traducir.

No des por cumplidos ED-21 a ED-29 simplemente porque aparezcan estas palabras en el código o en la documentación. Debes verificar su funcionamiento con manuscritos reales.

# 6. ARQUITECTURA DE ANÁLISIS: SEIS CAPAS COMPLEMENTARIAS

Implementa y conecta las seis capas previstas en el diseño original. No deben ser seis motores duplicados que procesen todo por separado, sino componentes coordinados que aporten evidencias complementarias.

## Capa 1. Documental

Debe reconstruir la estructura del documento:

- Capítulos.
- Secciones.
- Párrafos.
- Escenas.
- Diálogos.
- Bloques narrativos.
- Transiciones.
- Posición y orden de los elementos.

No debe confundir un párrafo largo con una escena, ni una separación tipográfica con un cambio narrativo.

Debe soportar documentos largos y novelas completas.

## Capa 2. Lingüística

Incorporar Stanza como herramienta lingüística cuando resulte adecuada:

- Segmentación.
- Lematización.
- Etiquetado morfosintáctico.
- Dependencias sintácticas.
- Reconocimiento de entidades.
- Información lingüística útil para la interpretación narrativa.

Estudiar e integrar la correferencia de Stanza u otra alternativa gratuita apropiada para identificar referencias a personajes y entidades.

No utilizar spaCy como motor principal de esta arquitectura.

No introducir listas interminables de palabras permitidas o prohibidas.

No resolver los problemas mediante reglas ad hoc que solo funcionen con el documento de prueba.

## Capa 3. Personajes

Construir un modelo de personajes que permita:

- Identificar personajes y variantes de sus nombres.
- Resolver referencias y pronombres.
- Reconstruir relaciones.
- Diferenciar quién habla y a quién se dirige.
- Registrar rasgos, objetivos, motivaciones y conocimientos.
- Seguir la evolución a lo largo de los capítulos.
- Detectar contradicciones reales en su comportamiento o identidad.

Cada conclusión importante debe poder relacionarse con evidencias del manuscrito.

## Capa 4. Continuidad

Reconstruir:

- Cronología.
- Espacios.
- Desplazamientos.
- Secuencia de acontecimientos.
- Continuidad de objetos y elementos relevantes.
- Relaciones causa-efecto.
- Información conocida por cada personaje.
- Cambios de situación.
- Contradicciones entre capítulos.

Distinguir una contradicción de un salto temporal, una elipsis, un recuerdo, una anticipación o un cambio deliberado de punto de vista.

## Capa 5. Literaria

Evaluar:

- Estructura narrativa.
- Escenas.
- Ritmo.
- Diálogos.
- Acción.
- Drama.
- Tensión.
- Humor.
- Descripción.
- Voz narrativa.
- Estilo.
- Repeticiones.
- Evolución de personajes.
- Coherencia del género.
- Función de cada capítulo.
- Equilibrio entre narración, diálogo y descripción.

La evaluación debe comprender la obra en su conjunto.

## Capa 6. Auditoría y validación cruzada

Contrastar los resultados de las capas anteriores.

- Evitar conclusiones contradictorias.
- Detectar análisis sin evidencia.
- Identificar incertidumbres.
- Evitar duplicidades.
- Distinguir observación de interpretación.
- Comprobar que las puntuaciones se corresponden con los hallazgos.
- Reducir falsos positivos y falsos negativos.
- No presentar una hipótesis como un hecho.

La IA narrativa debe aportar comprensión semántica y contextual, no limitarse a buscar palabras o calcular porcentajes.

## Integración de NVIDIA Step 5

Comprueba la integración real de NVIDIA Step 5 en el análisis editorial.

No basta con que esté disponible en el OCR o aparezca en la lista de motores. Debes comprobar si Editorial lo utiliza realmente, qué información aporta y cómo se contrasta con las demás capas.

Si no participa en Editorial, determina si puede incorporarse de forma gratuita y técnicamente viable sin duplicar motores ni comprometer la estabilidad.

No afirmes que está integrado hasta demostrarlo con trazas o pruebas reproducibles.

# 7. MEMORIA ESTRUCTURADA DE CADA NOVELA

El análisis debe construir una representación estructurada de cada manuscrito.

Debe contener, como mínimo:

- Identidad y descripción de personajes.
- Relaciones entre personajes.
- Cronología de acontecimientos.
- Lugares y espacios.
- Capítulos y escenas.
- Acontecimientos relevantes.
- Evolución narrativa.
- Información conocida por los personajes.
- Motivos y elementos recurrentes.
- Contradicciones potenciales.
- Evidencias textuales y referencias de ubicación.

La memoria debe pertenecer al documento analizado y no mezclarse con la de otros usuarios o manuscritos.

Debe poder utilizarse para contrastar capítulos posteriores con los anteriores.

No debe inventar información ausente del manuscrito.

# 8. HERRAMIENTAS Y RECURSOS

Prioriza herramientas gratuitas, locales o de coste cero cuando sean suficientes.

Puedes incorporar Stanza, correferencia, modelos narrativos y validación cruzada si aportan una mejora demostrable.

No incorpores:

- Servicios de pago sin autorización.
- Dependencias innecesariamente pesadas.
- Motores duplicados que hagan el mismo trabajo.
- Soluciones que dependan de credenciales no disponibles.
- Reglas específicas para aprobar un documento concreto.

Aprovecha la infraestructura existente y el OCR v3.9.0.

No conviertas la investigación de herramientas en el trabajo principal. Investiga lo imprescindible, decide, integra y prueba.

# 9. PUNTUACIONES Y RECOMENDACIONES

Las puntuaciones deben tener una relación demostrable con el contenido.

Para cada dimensión:

1. Define qué se está evaluando.
2. Identifica las evidencias que justifican la valoración.
3. Distingue problemas reales de decisiones narrativas.
4. Evita penalizaciones por ausencia de elementos que no son obligatorios.
5. Comprueba que las distintas dimensiones no se contradicen.
6. Evita que un recuento de palabras, escenas, diálogos o marcadores determine por sí solo una puntuación.

Las recomendaciones deben ser concretas, coherentes con el contexto y útiles para el autor.

No inventes errores ni sugieras cambios que deterioren una decisión estilística deliberada.

El usuario debe poder entender por qué se realiza cada observación.

# 10. DOCUMENTOS DE PRUEBA OBLIGATORIOS

Recupera los documentos de prueba originales y utilízalos. No sustituyas los originales por textos nuevos más sencillos.

Debes incluir, como mínimo:

### A. Novela de referencia: «Los cuatro vértices del corazón: El Salto»

Recupera el manuscrito y las pruebas originales asociadas.

Comprueba la comprensión de la obra completa, los personajes, las relaciones, la cronología, los espacios, las escenas, la estructura y las valoraciones.

### B. Documento de veinte capítulos

Utiliza el documento de prueba original de veinte capítulos.

En pruebas anteriores se detectaron resultados absurdos:

- Se informó de 21 párrafos cuando el documento tenía 20 capítulos.
- Se identificaron solo 5 diálogos.
- Se informó de un 0 % de acción/drama.
- Se penalizó la cantidad de marcadores temporales o espaciales.

Comprueba que estos errores están realmente resueltos y que no se han ocultado mediante excepciones.

### C. Manuscrito científico-narrativo de seis capítulos

Recupera el segundo manuscrito de prueba, con Vega e Iker.

Debe comprobarse:

- Seis capítulos reales.
- Evolución de personajes.
- Voces diferenciadas.
- Cambios de registro.
- Acción y tensión.
- Terminología científica.
- Tecnicismos.
- Anglicismos.
- Latinismos.
- Neologismos.
- Extranjerismos.
- Repeticiones deliberadas.

El motor debe distinguir vocabulario correcto, préstamos, neologismos y decisiones estilísticas.

### D. Novela extensa de aproximadamente 80.082 palabras

Recupera la novela larga utilizada en las pruebas.

Comprueba que la segmentación, la memoria narrativa, la identificación de escenas y el análisis no se degradan por el tamaño.

No puede considerarse terminado un motor que funcione con textos cortos pero falle al analizar una novela completa.

### E. Pruebas adicionales

Utiliza los documentos originales y añade pruebas variadas si son necesarias:

- Narrativa contemporánea.
- Ciencia ficción.
- Drama.
- Acción.
- Humor.
- Diálogos extensos.
- Narración descriptiva.
- Narración con saltos temporales.
- Historias con varios puntos de vista.

No ajustes el motor para aprobar exclusivamente estos documentos. Las pruebas deben medir generalización.

# 11. INCIDENCIAS QUE DEBES RECUPERAR

Busca en el historial y la documentación todas las incidencias editoriales recogidas antes de v3.9.0.

Recupera las ED-01 a ED-29 y cualquier incidencia adicional.

Comprueba especialmente:

- Conteo erróneo de capítulos, párrafos, diálogos y escenas.
- Identificación insuficiente de acción y drama.
- Penalización injustificada por falta de marcadores temporales o espaciales.
- Incapacidad para reconocer repeticiones deliberadas.
- Falta de comprensión de la evolución de personajes.
- Análisis superficial de la obra completa.
- Puntuaciones que no se corresponden con el contenido.
- Traducciones incompletas.
- Aparición de claves internas.
- Errores derivados de segmentar incorrectamente el documento.
- Problemas con manuscritos extensos.

No cierres una incidencia por haber añadido una comprobación automatizada. Debe existir una prueba que demuestre que el comportamiento es correcto.

# 12. PRUEBAS Y CRITERIOS DE ACEPTACIÓN

Ejecuta las pruebas unitarias, de integración, regresión y extremo a extremo necesarias para Editorial.

Comprueba:

- Que los seis componentes colaboran correctamente.
- Que la memoria narrativa se construye y utiliza.
- Que los personajes se identifican de forma coherente.
- Que la cronología y la continuidad se reconstruyen correctamente.
- Que las escenas y diálogos se reconocen con sentido.
- Que las repeticiones deliberadas no se penalizan automáticamente.
- Que las puntuaciones están justificadas.
- Que las recomendaciones son contextuales.
- Que los documentos extensos se procesan correctamente.
- Que las traducciones de Editorial están completas.
- Que no aparecen claves técnicas.
- Que el OCR v3.9.0 continúa entregando el texto correctamente.
- Que no se han alterado los otros módulos.

Para afirmar que se alcanza el 95–98 % de fiabilidad, define una metodología medible:

- Casos de prueba.
- Resultado esperado.
- Resultado obtenido.
- Errores reales.
- Falsos positivos.
- Falsos negativos.
- Evidencia textual.
- Porcentaje calculado.

No inventes un porcentaje ni lo deduzcas del número de tests superados. Si no se alcanza el objetivo, continúa corrigiendo y vuelve a probar.

# 13. CONDICIONES TÉCNICAS Y DE SEGURIDAD

Antes de modificar:

- Comprueba la rama, versión y estado real del repositorio.
- Lee la documentación vigente.
- Recupera los cambios anteriores y las tareas pendientes.
- Haz una copia de seguridad de los archivos que vayas a modificar.
- Identifica las dependencias y servicios disponibles.

Durante el trabajo:

- No sobrescribas datos de usuarios.
- No elimines documentos.
- No alteres permisos ni aislamiento entre usuarios.
- No cambies contratos de API ajenos a Editorial.
- No rompas funciones existentes.
- No elimines código útil del OCR.
- No introduzcas credenciales ni secretos en el repositorio.
- No instales dependencias de pago.
- No modifiques producción.

Si necesitas modificar una parte compartida para resolver un bloqueo de Editorial, limita el cambio a lo imprescindible y demuestra que no afecta a los demás módulos.

# 14. AUTONOMÍA: NO DETENERSE PREMATURAMENTE

Este encargo forma parte de un megaprompt que ya te había ordenado continuar automáticamente después del OCR.

Por tanto:

- No esperes una nueva confirmación para empezar Editorial.
- No entregues un informe de investigación como sustituto de la implementación.
- No te detengas después de corregir tres defectos.
- No consideres 78 comprobaciones nuevas como cumplimiento de los 29 requisitos.
- No entregues una lista de tareas pendientes mientras todavía puedas resolverlas.
- No vuelvas a realizar el trabajo de OCR ya terminado.
- No solicites al usuario que vuelva a explicar el megaprompt.
- No interrumpas el trabajo por cuestiones que puedas resolver autónomamente y de forma reversible.

Continúa implementando, probando, corrigiendo y repitiendo las pruebas hasta completar el encargo.

Detente únicamente ante un bloqueo real que requiera una decisión o credencial del usuario, o ante un riesgo que no puedas resolver de forma segura.

# 15. CONTROL DE VERSIONES Y DOCUMENTACIÓN

Cuando los cambios estén terminados:

- Incrementa la versión de LibraryDS de forma coherente con las convenciones del proyecto.
- No alteres ni falsifiques la versión de producción.
- Documenta la nueva versión local.
- Actualiza el documento de continuidad de LibraryDS.
- Conserva el informe de OCR v3.9.0.
- Crea un informe específico de Análisis Editorial.
- Documenta arquitectura, capas, dependencias y funcionamiento.
- Registra los 29 requisitos con su estado y evidencia.
- Incluye pruebas realizadas y resultados.
- Registra limitaciones reales que sigan existiendo.
- Documenta cómo revertir los cambios.
- Mantén la interfaz de Editorial sin cambios visuales.

# 16. INFORME FINAL OBLIGATORIO

Solo cuando hayas terminado la implementación y las pruebas, entrega:

1. Ubicación del megaprompt original recuperado y confirmación de que se han conservado todos sus requisitos.
2. Estado de ED-01 a ED-29, uno por uno, con evidencia.
3. Arquitectura de las seis capas implementadas.
4. Integración real de Stanza, correferencia y NVIDIA Step 5, indicando qué se utiliza efectivamente.
5. Estado de la memoria estructurada por novela.
6. Resultados de cada manuscrito de prueba.
7. Fiabilidad medida, metodología y errores encontrados.
8. Falsos positivos y falsos negativos detectados.
9. Traducciones y comprobación de textos visibles.
10. Pruebas de regresión que demuestren que OCR, Corrección, Traducción y Análisis Literario no han sido alterados.
11. Versión local resultante.
12. Archivos modificados y documentación generada.
13. Copia de seguridad y procedimiento de reversión.
14. Incidencias que realmente no hayan podido resolverse y motivo concreto.

No marques como completado un requisito sin evidencia.

---

## INSTRUCCIÓN FINAL

**Retoma ahora la fase 4 del megaprompt maestro original: ANÁLISIS EDITORIAL.**

Recupera el texto original, vuelve a incorporarlo íntegramente si es necesario y utiliza esta ampliación para cubrir todos los puntos que el informe OCR v3.9.0 no ha demostrado.

El OCR v3.9.0 se conserva como trabajo terminado. Editorial es el trabajo pendiente.

Tu objetivo no es entregar otro informe prometedor: es conseguir que Análisis Editorial comprenda y evalúe una novela completa con rigor profesional, contexto, coherencia y resultados fiables.

Trabaja hasta completar el encargo. No despliegues ni modifiques producción.