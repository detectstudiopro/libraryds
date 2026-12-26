# REGISTRO DE DESPLIEGUE — LibraryDS v3.23.1 (envío individual con entregabilidad)

**Fecha:** 25 de noviembre de 2026 · **Servicio:** OuiHeberg #75382 (`a31c7d6c`)
**Versión anterior:** v3.23.0 · **Versión desplegada:** **v3.23.1**
**Autorización:** expresa del propietario («despliega»). Origen: el «Mostrar
original» de una prueba detectó que el envío individual no llevaba las mejoras.

## 1. Ficheros transferidos (5, verificados por SHA-256 local = remoto)

| Fichero | Bytes | SHA-256 |
|---|---|---|
| `backend/correo_envio.py` | 38.265 | `9772113e438fae34…` |
| `backend/app.py` | 336.350 | `ab73c4ea5256d015…` |
| `CHANGELOG.md` | 125.077 | `652938c475bafb60…` |
| `version.txt` | 7 | `947ca8bdf5cec21d…` (3.23.1) |
| `backend/version.txt` | 7 | `947ca8bdf5cec21d…` (3.23.1) |

Método: SFTP, una operación por sesión, verificación por descarga + SHA-256
tras cada fichero. **5/5 al primer intento**, reverificados tras el reinicio
(**5/5 = manifiesto**). `app.py` solo cambió en la ruta de prueba del correo
automático.

## 2. Copias de seguridad

- `versiones/paquete_v3.23.1-20261125/comparacion-produccion/`: los 5 ficheros
  reales de producción (v3.23.0) —reversión byte a byte—.
- Previos intactos (`paquete_v3.23.0-20261125/`, `backup-pre-changelog-limpio-20261125/`).

## 3. Reinicio

**Un solo reinicio**, hecho por el propietario en OuiPanel a las ~18:2x del
25/11/2026.

## 4. Comprobaciones (ejecutadas tras el reinicio)

| Comprobación | Resultado |
|---|---|
| `/health` | **200 · `{"status":"ok","version":"3.23.1"}`** |
| Portada · CSS · JS · diccionarios · manual | **200** todos |
| `GET` y `POST` `/api/correo/baja/x?i=es` | **200** los dos |
| Página de acceso (`/?recuperar=`) y de alta (`/api/correo/alta/x`) | **200** (recuperación operativa) |
| Rutas privadas (`/api/admin/correo/automatico`, `/api/admin/correo`, `/api/usuarios`, `/api/admin/estado`, `/datos/usuarios.json`) · `POST /api/auth/nombre` · `POST /api/auth/login` vacío | **401** todas |
| SEO | sitemap 200 · XML con las 2 URLs · robots 200 sin puerto |
| Integridad | **5/5** ficheros remotos = manifiesto |
| Código remoto | `correo_envio.py` con las cabeceras del envío individual (9 coincidencias) |

Peticiones de verificación con `User-Agent: LDS-VERIFICACION-V3.23.1` (18:32 h).

## 5. Prueba del propietario (18:27 h) — correo de prueba SMTP

«Mostrar original» del correo enviado con el botón de la sección SMTP:

```
From:           LibraryDS <detect.studio.pro@gmail.com>   ← nombre visible (NUEVO)
Reply-To:       detect.studio.pro@gmail.com                ← NUEVO
Auto-Submitted: auto-generated                             ← NUEVO
```

Antes de este despliegue ese mismo correo salía con `From:` pelado y sin las
otras dos cabeceras: **queda demostrado que v3.23.1 está viva en producción**.
Ese correo no lleva `List-Unsubscribe` a propósito: es una prueba 1:1 sin
enlace de baja (no se inventa la cabecera donde no aplica).

## 6. Pendiente de comprobar por el propietario (la prueba del correo real)

Pulsar **«Envia prova al meu correu»** en el bloque **Correo automático de
novedades** (NO el botón «Correu de prova» de la sección SMTP de arriba: este
último es la prueba simple). Ese correo debe traer además:
`List-Unsubscribe: <https://libraryds.duckdns.org/api/correo/baja/TOKEN?i=ca>`,
`List-Unsubscribe-Post: List-Unsubscribe=One-Click`, las dos partes
(`text/plain` + `text/html`) y `SPF: PASS`, `DKIM: PASS`.

## 7. Reversión (si hiciera)

Subir los 5 ficheros de `comparacion-produccion/` (mismo bucle SFTP + SHA) y
**un solo reinicio**.