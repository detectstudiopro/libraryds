# LIBRARYDS — TAREA PARA LA COLA DE OPENCODE
# Diálogo de correo en Administración: envío de correos a usuarios con plantillas
# (Novedades · Errores o caídas · Reinicios programados · Editable)

Identificador: `CORREO-ADMIN-001` · Prioridad: **alta**
Estado: **PENDIENTE** — **NO INICIADA** hasta que el encargo en ejecución
(quejas de novedades v3.20.8) esté completamente terminado, desplegado,
verificado en producción y con su informe final entregado.

**Comprobado el 18/11/2026: el texto literal del propietario NO contiene ninguna
mención a SoundDS ni SkateDS.** No hay confusión de proyecto: la aplicación
nombrada en todo el encargo es LibraryDS. El único sitio genérico era
`[Nombre de la App]` en la plantilla de «Novedades», que se RESUELVE a
**LibraryDS** (es una variable de plantilla, no una errata).

## 0. INSTRUCCIÓN PRIORITARIA: NO INTERRUMPIR EL TRABAJO EN CURSO

Esta tarea se registró el 18/11/2026 mientras estaba en ejecución el arreglo de
las tres quejas de novedades (v3.20.8). Está **prohibido** abandonar, pausar,
sustituir o reducir el encargo en ejecución para empezar esta tarea.

Al cumplirse la condición de inicio, se recupera de la cola y se **inicia sin
esperar a que el propietario la recuerde**. No se marca terminada hasta probar
el envío real de las tres plantillas y entregar el resultado.

## 1. TEXTO LITERAL DEL ENCARGO (del propietario, 18/11/2026)

> desde Admin. Un botón que me abra un cuadro flotante para: Poder enviar correos a los usuarios.
>
> Funciones:
> - **Nombre del remitente:** LibraryDS
> - **Correo, el configurado:** detect.studio.pro@gmail.com
> - **A quien:** Función de A uno, a los seleccionados, a todos. **en CCO**
> - **Asunto:** desplegable con **Novedades**, **Errores o caídas de la app**,
>   **Reinicios programados** y un **editable** para poner lo que quiera.
> - **Cuerpo del mensaje por defecto a todos los mensajes que salgan:** Logo de
>   marca y nombre LibraryDS
>
> **Para Novedades:**
>
> Tenemos muy buenas noticias. Acabamos de lanzar una nueva actualización en
> LibraryDS diseñada para que la experiencia sea aún mejor.
>
> ¿Qué hay de nuevo? • [Nombre de la función]: [Explicación breve en una línea
> de qué hace y cómo ayuda al usuario]. *Editable en la plantilla* •
> [Mejora adicional]: [Detalle corto, ej. Hemos rediseñado la pantalla de inicio
> para que sea más rápida]. *Editable en la plantilla*
>
> ¿Cómo probarlo? Solo abre: https://libraryds.duckdns.org en tu dispositivo. Si
> no ves la actualización aún espérate un rato y vuelve a probarlo.
>
> Pruébalo y cuéntanos qué te parece respondiendo a este correo.
>
> Un saludo, El equipo de LibraryDS
>
> **Para errores o caídas:**
>
> Hola [Nombre del usuario],
>
> Te escribimos para informarte que en estos momentos LibraryDS está
> experimentando problemas técnicos que afectan a el funcionamiento de la App.
>
> ¿Qué estamos haciendo? Nuestro equipo técnico ya ha identificado el origen del
> fallo y está trabajando con máxima prioridad para restablecer el servicio lo
> antes posible. • Estado actual: En proceso de reparación. • Tus datos: Tu
> cuenta y toda tu información están completamente a salvo.
>
> Te volveremos a escribir en cuanto todo vuelva a funcionar con normalidad.
> Pedimos disculpas por las molestias ocasionadas.
>
> Gracias por tu paciencia, El equipo de LibraryDS
>
> **Para reinicios del servidor:**
>
> Hola [Nombre del usuario],
>
> Te informamos que hoy realizaremos un reinicio rutinario en nuestros
> servidores para aplicar mejoras de rendimiento y estabilidad en LibraryDS.
>
> ¿Cómo te afectará? • Horario previsto: Hoy, de [Hora inicio] a [Hora fin]
> ([Zona horaria, ej. hora peninsular]). *Editable en la plantilla* • Duración
> estimada: Unos 10-15 minutos. • Impacto: Es posible que experimentes una breve
> desconexión o que la app tarde unos segundos más en cargar durante ese
> intervalo.
>
> Te recomendamos guardar cualquier cambio que estés realizando unos minutos
> antes de la hora indicada. Pasado ese tiempo, todo volverá a funcionar con
> normalidad de forma automática.
>
> Gracias por tu comprensión, El equipo técnico de LibraryDS
>
> **1.** El logo **no** debe estar como base64 — debe incrustarse por la **URL pública**.
>
> **2.** Idioma de envío elegible (esos mismos textos en **ca/es/en**) y la
> **baja de avisos** con **exclusión automática y gestión desde Admin**. Esto
> último debe aparecer como **unsubscribe** y automáticamente cuando quiera
> enviar un mensaje desde Admin, **no se envíe al que lo haya marcado**. Pero
> que pueda ser **reversible**: si el usuario quiere volver a recibir correos,
> que se pueda activar de nuevo.

### 2b. ACLARACIÓN DEL PROPIETARIO (18/11/2026, mismo día)

Dos matices sobre las plantillas, que **prevalecen sobre cualquier lectura
propia** del texto literal:

- **`[Nombre del usuario]` NO es editable: es FIJO y se recoge de los datos que
  ya tenemos.** Se resuelve en el momento del envío, por cada destinatario, con
  el nombre de usuario de su cuenta (sin campo que rellenar a mano). Si una
  cuenta no tiene nombre utilizable, se usa un saludo neutro («Hola,») en lugar
  de inventar el dato: nada de plantillas con huecos a la vista.
- **`[Hora inicio]` y `[Hora fin]` SÍ son editables** en la plantilla: son del
  reinicio concreto que se anuncia, no un dato del usuario.

**SMTP (18/11/2026, hecho por el propietario): CONFIGURADO Y VERIFICADO EN
PRODUCCIÓN.** El correo del remitente está activo en Administración → Correo
(`detect.studio.pro@gmail.com`) y el propietario **ha recibido el correo de
prueba**: el envío real funciona. La tarea no vuelve a tocar esa configuración;
solo comprueba al empezar que sigue activa antes de usarla.

## 2. ENTORNO CONOCIDO (verificar al ejecutar, no dar por supuesto)

- **SMTP ya existe** en `backend/app.py`: `_smtp_config()` lee `smtp_activo`,
  `smtp_host`, `smtp_puerto` (587 por omisión), `smtp_usuario`, `smtp_contrasena`,
  `smtp_desde` y `smtp_starttls` de la configuración (`config_ia.json` en el
  espacio de datos aislado). `_enviar_correo(...)` conecta con `smtplib`
  (timeout 20 s) y, si SMTP no está configurado, deja el mensaje en el buzón
  local en lugar de simular un envío.
- **Hoy SMTP está DESACTIVADO** (interruptor en Administración → Correo).
  Activar y configurar el remitente real (`detect.studio.pro@gmail.com` o el que
  el propietario indique) es parte de la tarea, con verificación real de envío.
- **Usuarios** con cuenta propia: la lista se obtiene del almacén de usuarios
  (`auth.py`, `<LDS_DATOS>/usuarios.json`). Las cuentas creadas por OAuth
  (Google/Microsoft) no tienen acceso por contraseña dentro de la app: **no se
  les envía correo recuperando contraseñas**, pero sí pueden recibir estos
  avisos (su dirección viene del proveedor).
- **Idiomas**: diccionarios en `frontend/idiomas/{es,ca,en}.json` e i18n de
  backend (`backend/i18n.py`). Las plantillas nuevas deben existir en los tres
  con paridad comprobada.
- **Panel de Administración** vive en `frontend/index.html` (`#panel-admin`) con
  su lógica en `script.js` y bloques inyectados por `auth.js`. Se mide su
  contenido real en el navegador, no a ojo (la queja 1 de v3.20.8 salió
  precisamente de una maquetación larguísima y sin medir).

## 3. REQUISITOS DESGLOSADOS

1. **Acceso**: botón en Administración que abra un **cuadro flotante** propio
   (no una sección más del panel: es un diálogo con su apertura y cierre).
2. **Remitente**: nombre *LibraryDS*, correo el configurado en SMTP
   (`smtp_desde`), no uno escrito a mano.
3. **Destinatarios**: a uno / a varios seleccionados / a todos, **en CCO**
   (nadie ve las direcciones de los demás; nunca en CC ni en Para visibles).
4. **Asunto**: desplegable con las tres categorías (Novedades, Errores o
   caídas, Reinicios programados) **más** un asunto libre editable.
5. **Cuerpo**: plantilla por defecto de cada categoría, **editable antes de
   enviar**, con las partes variables marcadas como las del encargo
   (`[Nombre del usuario]`, `[Nombre de la función]`, `[Hora inicio]`…).
6. **Identidad visual**: logo **por URL pública** (`https://libraryds.duckdns.org/img/logo.png` o la ruta real del logo) incrustado con `<img src="…">`, **nunca en base64** (peso, filtros de correo y portabilidad).
7. **Idioma de envío**: es/ca/en elegible; las plantillas existen en los tres y la
   paridad se comprueba como el resto de la app.
8. **Baja de avisos (unsubscribe)**:
   - enlace al pie de cada correo, por usuario e intransferible;
   - el que se dé de baja queda **excluido automáticamente** del envío siguiente;
   - **gestionable desde Administración** (ver quién está de baja y reactivarlo);
   - **reversible**: el usuario puede volver a activarlo desde el propio correo.
9. **Honestidad del envío**: si SMTP falla o está desactivado, el diálogo lo dice
   claro («no se ha enviado: SMTP sin configurar») en lugar de confirmar un
   envío que no ha ocurrido.

## 4. CRITERIOS DE ACEPTACIÓN

- El diálogo se abre desde Administración y se cierra (X, Escape y clic fuera).
- Envío real comprobado con las TRES plantillas a una cuenta de prueba, en los
  tres idiomas, recibidos y legibles.
- CCO real: varios destinatarios, ninguno ve a los demás.
- El destino marcado como «baja» no recibe correo; la reactivación funciona.
- El logo sale por URL pública; el correo no lleva base64.
- Sin regresión: `pruebas_auth_oauth.py`, `pruebas_i18n_backend.py` y las
  baterías de Administración en verde; `/health` intacto; usuarios, claves y
  `/datos/` sin tocar.
- Documentación al día (`CHANGELOG.md`, `PROGRESO.md`, `COLA-TRABAJO.md`).

## 5. REGLAS DE CONVIVENCIA (del proyecto)

- Coste 0: SMTP del propio Gmail configurado, sin servicios de pago.
- Producción: **no reiniciar** el servicio sin autorización expresa; un solo
  reinicio por despliegue que lo requiera.
- Pruebas locales con datos aislados (`aislar_datos`), jamás contra
  `/datos/` real ni con usuarios reales como conejillo de indias.
- El correo de los usuarios no se muestra, no se registra y no viaja en las
  respuestas: solo se usa para el envío.