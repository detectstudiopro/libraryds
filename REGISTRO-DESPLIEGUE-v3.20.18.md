
---

## Ampliación del 20/11/2026: v3.20.19 (vista previa real del correo)

**Paquete:** `versiones/paquete_v3.20.19_despliegue_20261120_081113/` (13 ficheros,
**13/13 verificados por descarga**).

**Qué se añadió:** la vista previa del correo, pedida por el propietario, con el
patrón de SoundDS: panel flotante delante del de redactar + `iframe` + el
servidor compone el correo con el mismo código que el envío real. Se actualiza
solo al cambiar asunto, cuerpo, idioma, horas o destinatario.

**Verificado en producción (20/11/2026):** abre el panel, muestra el correo real
(logo, «ASSUMPTE», el asunto, «Hola persona_fba941f1e33c:» y el cuerpo), y al
añadir « · CAMBIO» al asunto el texto del panel cambió. Cierra con su botón.

**Nota de proceso:** la primera subida falló (usé rutas relativas en `lcd`, que
solo cambia el directorio LOCAL); la verificación por descarga lo detectó
(4/13) y se repitió con rutas absolutas hasta 13/13.

---

## Ampliación del 20/11/2026: v3.20.20 (el remitente ya no recibe copia)

**Paquete:** `versiones/paquete_v3.20.20_despliegue_20261120_114043/` (6 ficheros,
6/6 verificados por descarga). `/health` → **3.20.20** tras el reinicio.

**Defecto real encontrado por el propietario:** al enviar a «Varios», el correo
del remitente recibía copia de cada mensaje (medido en el RCPT TO: 3 cuentas →
6 destinos). Se corrigió poniendo el destinatario en el «Para» y en CCO: ahora
sale **un correo por persona y el remitente no recibe nada**.

**Nota de proceso (tercera vez que pasa):** la subida falló usando una ruta
relativa en `lcd`, que solo cambia el directorio LOCAL; lo detectó la
verificación por descarga (4/6) y se corrigió con rutas absolutas. De ahora en
adelante, siempre rutas absolutas + verificación por descarga.
