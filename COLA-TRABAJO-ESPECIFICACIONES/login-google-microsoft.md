# LIBRARYDS — SIGUIENTE FASE: LOGIN CON GOOGLE Y MICROSOFT, CON EJECUCIÓN CONDICIONADA

## 1. PRIORIDAD Y ORDEN DE EJECUCIÓN

Esta tarea queda registrada en la cola de OpenCode, pero **NO debes empezar a ejecutarla todavía**.

La prioridad actual es terminar completamente el trabajo del motor de Análisis Editorial de LibraryDS.

Debes respetar obligatoriamente este orden:

1. Terminar todas las capas pendientes del Análisis Editorial.
2. Completar la clasificación de escenas basada en evidencia lingüística.
3. Corregir la extracción de evidencias, excluyendo portadas e índices.
4. Completar la Capa 6 de auditoría.
5. Terminar la integración con NVIDIA Step 5 y comprobar el análisis completo que consume la API.
6. Completar la normalización de densidades relativas y la adaptación por género, evitando porcentajes artificialmente inflados.
7. Ejecutar las pruebas con documentos reales y corregir los problemas encontrados.
8. Comprobar que los resultados editoriales son coherentes, están respaldados por evidencias reales y no presentan regresiones.
9. Documentar los cambios, guardar una versión estable y verificar que el trabajo editorial está realmente terminado.

**Solamente cuando el Análisis Editorial esté terminado, probado y documentado, comenzarás automáticamente esta tarea de autenticación.**

No interrumpas el trabajo editorial para empezar con Google o Microsoft. No olvides esta tarea ni la reduzcas a una nota genérica.

## 2. OBJETIVO DE ESTA FASE

Incorporar al login de LibraryDS el acceso mediante cuentas de Google y Microsoft, aprovechando las mejoras técnicas y visuales realizadas en SkateDS.

Esta tarea pertenece exclusivamente a LibraryDS. Mantén separados los proyectos, usuarios, sesiones, credenciales, configuraciones y datos de ambas aplicaciones.

## 3. REVISIÓN DEL ESTADO EXISTENTE

Cuando llegue el turno de ejecutar esta fase:

- Comprueba la versión y el estado real de LibraryDS.
- Lee la documentación vigente.
- Revisa la arquitectura actual de autenticación.
- Comprueba el login existente: usuario y contraseña, recuperación de contraseña, prueba gratuita, acceso Free y activación Pro.
- Recupera cualquier trabajo anterior relacionado con OAuth de Google.
- Comprueba qué configuraciones y credenciales existen realmente para Google y Microsoft.
- Comprueba si existe alguna configuración previa aprovechable.
- Haz una copia de seguridad antes de modificar código o configuración.
- No sobrescribas ni elimines funcionalidades existentes.

No empieces de cero si existe trabajo aprovechable.

## 4. APROVECHAR LAS MEJORAS DE SKATEDS

Revisa la implementación de autenticación de SkateDS, especialmente la versión 15.11.1 y las correcciones de T-000.

Aprovecha las soluciones compatibles con LibraryDS:

- Resolución correcta de las URI públicas detrás de un proxy HTTPS.
- Compatibilidad con `X-Forwarded-Proto` y `X-Forwarded-Host`.
- Estado de los proveedores OAuth mediante GET.
- Protección mediante `state`, `nonce` y PKCE.
- Validación criptográfica de tokens y emisores.
- Gestión segura de callbacks.
- Detección de proveedores activados.
- Tratamiento correcto de errores.
- Diseño y presentación de los botones de Google y Microsoft.

No copies código indiscriminadamente. Adapta las soluciones a la arquitectura y autenticación propias de LibraryDS.

## 5. INCORPORAR GOOGLE Y MICROSOFT

Quiero dos botones nuevos en el login:

- Continuar con Google.
- Continuar con Microsoft.

Deben permitir iniciar sesión y registrar usuarios mediante sus respectivas cuentas, según las condiciones de acceso de LibraryDS.

Comprueba:

- Autenticación de cuentas personales de Google.
- Autenticación de cuentas personales Microsoft.
- Compatibilidad con cuentas profesionales y educativas de Microsoft.
- Obtención y validación segura de la identidad.
- Creación de cuentas cuando corresponda.
- Acceso posterior con la misma identidad.
- Gestión segura de sesiones.
- Tratamiento de usuarios que ya tienen una cuenta con el mismo correo.
- Prevención de duplicidades y suplantaciones.

No vincules automáticamente una identidad externa a una cuenta existente únicamente porque coincida el correo, sin verificar de forma segura la identidad y la titularidad.

Mantén intactos los permisos y niveles de usuario de LibraryDS: Administrador, Pro, Free e Invitado, según la clasificación actual de la aplicación.

El acceso mediante Google o Microsoft no debe conceder automáticamente privilegios Pro.

## 6. CONFIGURACIÓN INDEPENDIENTE DE PROVEEDORES

Cada aplicación debe tener sus propios clientes y credenciales OAuth.

- No reutilices el Client ID ni los secretos de SkateDS.
- Comprueba el cliente de Google que se había preparado anteriormente para LibraryDS.
- Recupera su configuración si sigue siendo válida.
- Comprueba si existe ya un registro de Microsoft para LibraryDS.
- Si falta alguna aplicación o credencial, prepara exactamente lo necesario para configurarla.
- No inventes secretos ni credenciales.
- No muestres valores sensibles en registros ni informes.

Comprueba primero el dominio público definitivo y la configuración HTTPS real de LibraryDS.

Las URI de retorno deben corresponder al dominio HTTPS definitivo y a las rutas reales del servidor. No utilices callbacks antiguos de localhost ni de una IP temporal.

Si una credencial requiere que yo intervenga en Google Cloud o Microsoft Entra, prepara el procedimiento y continúa con todo lo demás.

## 7. DISEÑO DEL LOGIN

Aprovecha las mejoras visuales del login de SkateDS.

Quiero que los botones de Google y Microsoft tengan:

- Logotipos oficiales y reconocibles.
- Texto perfectamente legible.
- Contraste adecuado.
- Alineación y proporciones correctas.
- Apariencia coherente con los proveedores.
- Tamaños y espaciados equilibrados.

Comprueba el resultado en Safari y Chrome, tanto en escritorio como en móvil.

Integra los dos botones sin perjudicar los elementos actuales de LibraryDS:

- Usuario.
- Contraseña.
- Recordar sesión.
- ¿He olvidado mi contraseña?
- Entrar.
- Registro y activación.
- Prueba gratuita de 7 días.
- Enviarme un código.
- Entrar como Free.
- Clave Pro.
- Activar Pro.

No elimines ni alteres las funciones existentes. El nuevo acceso social debe integrarse de forma natural en el diseño actual.

## 8. PRUEBAS OBLIGATORIAS

Crea y ejecuta pruebas para:

- Estado de Google y Microsoft.
- Activación y desactivación de cada proveedor.
- Inicio de sesión correcto.
- Registro de usuario nuevo.
- Reutilización de una identidad ya registrada.
- Protección contra callbacks manipulados.
- Validación de `state`, `nonce` y PKCE.
- Validación de firma y emisor.
- Rechazo de tokens inválidos.
- Gestión de sesiones.
- Conservación de roles y permisos.
- Ausencia de regresiones en el login tradicional.
- Funcionamiento de la prueba gratuita.
- Acceso Free.
- Activación Pro.
- Recuperación de contraseña.

Comprueba también que los cambios no afecten al aislamiento de datos entre usuarios.

No declares terminada la autenticación por el simple hecho de que aparezcan los botones: hay que demostrar el funcionamiento del flujo completo.

## 9. VERSIONADO Y DOCUMENTACIÓN

- Incrementa la versión de LibraryDS cuando corresponda.
- Actualiza los archivos de versión y caché.
- Conserva copias de seguridad.
- Documenta las configuraciones necesarias.
- Actualiza el documento de continuidad de LibraryDS.
- Registra pruebas, resultados y procedimiento de reversión.

## 10. PRODUCCIÓN Y AUTORIZACIONES

No despliegues ni modifiques producción sin mi autorización expresa.

Puedes desarrollar, configurar el entorno local, ejecutar pruebas y dejar preparada la versión.

Si necesitas credenciales o alguna intervención mía, completa primero todo lo que puedas y señala exactamente qué falta.

## 11. CRITERIO DE FINALIZACIÓN

Esta fase se considerará terminada cuando:

1. Google esté implementado y probado.
2. Microsoft esté implementado y probado.
3. Ambos botones estén integrados visualmente.
4. El login tradicional y las demás modalidades sigan funcionando.
5. Los roles y el aislamiento de usuarios estén conservados.
6. Las pruebas automatizadas estén superadas.
7. La versión esté documentada y preparada para validación.

No quiero solamente un diagnóstico o un plan de trabajo. Cuando llegue el turno de esta tarea, quiero que ejecutes la implementación completa y resuelvas los problemas que encuentres, deteniéndote únicamente ante bloqueos que realmente necesiten mis credenciales o decisiones.

**REGLA FINAL: no empieces esta tarea hasta haber terminado y validado completamente el Análisis Editorial de LibraryDS.**
