# REGISTRO DE DESPLIEGUE — LibraryDS v3.23.0 (entregabilidad del correo)

**Fecha:** 25 de noviembre de 2026 · **Servicio:** OuiHeberg #75382 (`a31c7d6c`)
**Versión anterior:** v3.22.1 · **Versión desplegada:** **v3.23.0**
**Autorización:** expresa del propietario («despliega»). Petición de origen: «que
los correos no vayan a la bandeja de spam».

## 1. Ficheros transferidos (5, verificados por SHA-256 local = remoto)

| Fichero | Bytes | SHA-256 |
|---|---|---|
| `backend/correo_envio.py` | 37.375 | `89facbcc14e8ecd9…` |
| `backend/app.py` | 335.675 | `359969fd5112b0e7…` |
| `CHANGELOG.md` | 123.860 | `0b268f8979f95d9b…` |
| `version.txt` | 7 | `efd9c4ad2a32228a…` (3.23.0) |
| `backend/version.txt` | 7 | `efd9c4ad2a32228a…` (3.23.0) |

Método: SFTP, una operación por sesión, verificación por descarga + SHA-256
tras cada fichero. **5/5 al primer intento**, reverificados tras el reinicio
(**5/5 = manifiesto**). `app.py` solo cambió en la ruta de baja (diff verificado).

## 2. Copias de seguridad

- `versiones/paquete_v3.23.0-20261125/comparacion-produccion/`: los 5 ficheros
  reales de producción (v3.22.1) descargados antes de subir —reversión byte a
  byte—.
- Previos intactos: `paquete_v3.22.1-20261124/`, `backup-pre-changelog-limpio-20261125/`.

## 3. Reinicio

**Un solo reinicio**, hecho por el propietario en OuiPanel a las ~16:0x del
25/11/2026. Antes del reinicio, `POST /api/correo/baja/x` daba **405** (el
proceso mantenía en memoria el código anterior); tras el reinicio da **200**.

## 4. Comprobaciones (ejecutadas tras el reinicio)

| Comprobación | Resultado |
|---|---|
| `/health` | **200 · `{"status":"ok","version":"3.23.0"}`** |
| Portada · style.css · script.js · auth.js · idiomas · manual | **200** todos |
| `GET /api/correo/baja/x?i=es` | **200** (ruta viva) |
| **`POST /api/correo/baja/x?i=es`** | **200** (el «un clic» de Gmail/Yahoo/Outlook funciona) |
| Fichero remoto `correo_envio.py` | contiene las cabeceras nuevas (`List-Unsubscribe-Post`, `Auto-Submitted`) |
| Fichero remoto `app.py` | `@app.route("/api/correo/baja/<token>", methods=["GET", "POST"])` |
| Rutas privadas (`/api/admin/correo/automatico`, `/api/usuarios`, `/api/admin/estado`, `/datos/usuarios.json`) · `POST /api/auth/nombre` | **401** todas |
| SEO | sitemap 200 · XML con las 2 URLs · robots 200 con `Sitemap:` sin puerto |
| Integridad | **5/5** ficheros remotos = manifiesto |

Peticiones de verificación con `User-Agent: LDS-VERIFICACION-V3.23.0` (16:01 h):
portada y sitemap, 200.

## 5. Pendiente de comprobar por el propietario (la prueba final)

1. **Administración → Correo → «Envia prova al meu correu»**.
2. En Gmail: abrir el correo → ⋮ → **«Mostrar original»** y confirmar:
   `List-Unsubscribe: …`, `List-Unsubscribe-Post: List-Unsubscribe=One-Click`,
   `Auto-Submitted: auto-generated`, `SPF: PASS`, `DKIM: PASS`.
3. Los dos consejos que más fallan tienen de tu lado: que los usuarios
   **respondan una vez** y **añadan el remitente a contactos**
   (`GUIA-ENTREGABILIDAD-CORREO.md`).

## 6. Reversión (si hiciera)

Subir los 5 ficheros de `comparacion-produccion/` (mismo bucle SFTP + SHA) y
**un solo reinicio**.