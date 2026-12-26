# GUÍA DE ENTREGABILIDAD — que los avisos no lleguen a spam

**Para:** el propietario de LibraryDS · **Estado:** v3.23.0 (lista para desplegar)
**Objetivo:** que los correos de LibraryDS lleguen a la bandeja de entrada, no
a spam. Todo lo de aquí cuesta **cero euros** y no cambia de proveedor.

## 1. Por qué un correo acaba en spam (y qué dependede de nosotros)

| Factor | Quién lo controla | Estado en LibraryDS |
|---|---|---|
| SPF / DKIM / DMARC del remitente | Gmail (dominio gmail.com) | ✅ Ya correcto: enviamos **desde** Gmail con su SMTP |
| Cabecera `List-Unsubscribe` (con enlace de un clic) | **Nuestra app** | ❌ **No existía** → los filtros veían «promoción sin forma de darse de baja». **Añadida en v3.23.0** |
| `Auto-Submitted: auto-generated` | **Nuestra app** | ❌ No existía → **Añadida** (RFC 3834) |
| `Reply-To` con dirección real | **Nuestra app** | ❌ No existía → **Añadida** |
| Texto real (no solo imagen) y enlace de baja visible | **Nuestra app** | ✅ Ya estaba (HTML con texto, logo por URL) |
| Reputación: que los usuarios abran, respondan, no marquen spam | **Los usuarios** | ⚠️ Depende de ti (ver §3) |
| Volumen: Gmail limita el envío masivo por SMTP | Gmail | ⚠️ Con la cuenta actual: hasta ~500 correos al día (cuentas Workspace, 2000). Folleto: si la lista crece mucho, mira §4 |

## 2. Lo que se ha añadido en el código (v3.23.0)

Cada correo sale ahora con:

```
Reply-To: detect.studio.pro@gmail.com
Auto-Submitted: auto-generated
List-Unsubscribe: <https://libraryds.duckdns.org/api/correo/baja/TOKEN?i=ca>,
                  <mailto:detect.studio.pro@gmail.com?subject=unsubscribe (usuario)>
List-Unsubscribe-Post: List-Unsubscribe=One-Click
```

- **Gmail, Yahoo, Outlook y iCloud** muestran al lector un botón
  «cancelar suscripción» junto al remitente: eso baja muchísimo las quejas de
  spam (la mayor causa de acabar en la carpeta).
- La URL de baja **acepta POST** (RFC 8058): por eso el botón de un clic
  funciona de verdad, no da error.
- Abrir el enlace a mano (GET) sigue funcionando igual: la página de baja
  ofrece «volver a activarlos».

## 3. Lo que puedes hacer tú (5 minutos, muy efectivo)

1. **Del propio Gmail remitente, envía un correo normal a cada usuario** y pídeles:
   - que respondan una vez (un «recibido» basta); y
   - que añadan `detect.studio.pro@gmail.com` a sus contactos.
   La respuesta y el contacto son la señal más fuerte de «esto no es spam».
2. **Si un correo acaba en spam**, el destinatario debe pulsar
   «No es spam» una vez: Gmail aprende y los siguientes llegan bien.
3. **No cambies el remitente** de un envío a otro: la reputación se construye
   sobre una dirección constante.
4. **Empieza suave**: con listas pequeñas y frecuencia baja (cada 3 días está
   bien). Si un día envías a 500 personas de golpe desde una cuenta que enviaba
   2, es cuando Gmail se pone nervioso.
5. **Contenido**: asunto claro, sin MAYÚSCULAS ni muchos signos, poco enlaces.
   Las plantillas actuales ya cumplen esto.

## 4. Cuando la lista crezca (decisión tuya, no ahora)

Hoy envías a 2 cuentas: Gmail sobrado. Si algún día tienes cientos de
suscriptores, la solución **de verdad** es un dominio propio (p. ej.
`avisos.libraryds.es`, ~10 €/año) con un proveedor de envío que tenga plan
gratuito (Brevo 300/día, Resend 3.000/mes, SendGrid 100/día) y DKIM firmado
por ese dominio. Eso es otra decisión: **no se ha hecho** y no cambia nada de
lo de arriba. No hace falta para el tamaño actual.

## 5. Cómo comprobar que funciona

1. Administración → Correo → **«Envia prova al meu correu»**.
2. En Gmail, abre el correo recibido → menú ⋮ → **«Mostrar original»**.
3. Comprueba que aparecen las líneas de §2 (en el original se ven como
   `List-Unsubscribe: ...`) y que `SPF: PASS`, `DKIM: PASS`.
4. Si `SPF` o `DKIM` salieran `FAIL`, el problema sería la cuenta de Gmail, no
   la app: avísame y lo investigo.

## 6. Reversión

Si algún proveedor se quejara del `List-Unsubscribe-Post`, se quitan esas dos
cabeceras en `backend/correo_envio.py` (una línea) y se vuelve a desplegar
`correo_envio.py`. La página de baja sigue existiendo en el cuerpo del correo,
así que la cancelación siempre está disponible.
---

## Anexo (v3.23.1) · qué correo mirar para comprobar las cabeceras

Hay **dos** botones de prueba yno confundirlos:

| Botón | Dónde está | Qué envía |
|---|---|---|
| «Correu de prova» | sección **SMTP** de Administración | un correo de texto sencillo, solo para comprobar que el servidor acepta el envío |
| **«Envia prova al meu correu»** | bloque **Correo automático de novedades** | **el correo real** (logo, HTML, enlace de baja y todas las cabeceras) |

Para comprobar la entregabilidad, usa el **segundo**: es el que representa lo
que recibirán los usuarios. En Gmail: ábrelo → ⋮ → «Mostrar original».
