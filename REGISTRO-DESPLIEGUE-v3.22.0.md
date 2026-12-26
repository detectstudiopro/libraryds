# REGISTRO DE DESPLIEGUE — LibraryDS v3.22.0 (correo automático de Novedades)

**Fecha:** 24 de noviembre de 2026 · **Servicio:** OuiHeberg #75382 (`a31c7d6c`)
**Versión anterior:** v3.21.1 · **Versión desplegada:** **v3.22.0**
**Autorización:** expresa del propietario («despliega»).

## 1. Ficheros transferidos (9, verificados por SHA-256 local = remoto)

| Fichero | Bytes | SHA-256 |
|---|---|---|
| `backend/app.py` | 335.383 | `313ccbbe9b05a829…` |
| `backend/correo_novedades_auto.py` (**nuevo**) | 19.961 | `7b860a882b04a10b…` |
| `frontend/auth.js` | 107.412 | `37a219bddc560f7f…` |
| `frontend/index.html` | 91.777 | `e43261db0ebdeddd…` |
| `frontend/idiomas/es.json` | 80.468 | `b6113bb630f977a6…` |
| `frontend/idiomas/ca.json` | 79.769 | `0a05971762c75ce7…` |
| `frontend/idiomas/en.json` | 76.214 | `46cebebd198f7704…` |
| `version.txt` | 7 | `46058ff89ee6dab8…` (3.22.0) |
| `backend/version.txt` | 7 | `46058ff89ee6dab8…` (3.22.0) |

Método: SFTP, una operación por sesión, verificación por descarga + SHA-256
tras cada fichero. **9/9 al primer intento.** El `app.py` de producción era el de
v3.21.1; su diff eran solo los añadidos de esta misión (las 4 rutas del correo
automático y el arranque del hilo programador).

## 2. Copias de seguridad

- `versiones/paquete_v3.22.0-20261124/comparacion-produccion/`: los 8 ficheros
  reales de producción (v3.21.1) descargados antes de subir —reversión byte a
  byte—. El módulo nuevo no necesita reversión: si `app.py` vuelve al anterior,
  nadie lo llama y el hilo no arranca.
- Previos intactos: `versiones/backup-pre-NoAISLOP-panel-20261123/` y
  `versiones/paquete_v3.21.1-20261124/`.

## 3. Reinicio

**Un solo reinicio**, hecho por el propietario en OuiPanel a las ~21:2x del
24/11/2026. El hilo programador del correo automático arrancó con el proceso.

## 4. Comprobaciones (todas ejecutadas tras el reinicio)

| Comprobación | Resultado |
|---|---|
| `/health` | **200 · `{"status":"ok","version":"3.22.0"}`** |
| Portada · manual · style.css · script.js | 200 (91.633 / 37.000 / 127.517 / 307.959 B) |
| `/auth.js` (nuevo panel) | 200 · 107.412 B · **contenido nuevo vivo** (marcadores `CAUTO` servidos) |
| `/idiomas/{es,ca,en}.json` | 200 · claves `srv_auto_*` servidas en los tres idiomas (verificado «Correu automàtic de novetats» en ca) |
| `GET /api/admin/correo/automatico` sin sesión | **401** (ruta nueva viva y protegida) |
| Rutas privadas (`/api/usuarios`, `/api/admin/estado`, `/api/documentos`, `/datos/usuarios.json`) | **401 todas** |
| `POST /api/auth/nombre` sin sesión | **401** (autenticación intacta) |
| SEO | sitemap 200 · XML con las 2 URLs públicas · robots 200 con `Sitemap:` sin puerto |
| Integridad final | **9/9** ficheros remotos coinciden con el manifiesto |

Peticiones de verificación con `User-Agent: LDS-VERIFICACION-V3.22.0` (21:28 h):
portada, sitemap y manual, todas 200.

## 5. Pendiente de comprobar por el propietario (sesión de administrador)

1. Entrar en **Administración → Correo**: bloque «Correo automático de
   novedades» (interruptor, hora:minuto, cada N días/versiones, idioma, URL).
2. Pulsar **«Enviar prueba a mi correo»**: llega UN correo real con las
   novedades de la versión en curso. (El correo del administrador debe estar
   guardado en su cuenta; si el SMTP no está configurado, dirá «SMTP no
   configurado» sin inventar el envío.)
3. Fijar hora y frecuencia deseadas y **Guardar programa**.

## 6. Reversión (si hiciera)

Subir los 8 ficheros de `comparacion-produccion/` (mismo bucle SFTP + SHA) y
**un solo reinicio**. Nada que reinstalar.