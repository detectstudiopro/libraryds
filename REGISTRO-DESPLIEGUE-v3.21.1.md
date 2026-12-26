# REGISTRO DE DESPLIEGUE — LibraryDS v3.21.1 (No AI Slop en Escritor)

**Fecha:** 24 de noviembre de 2026 · **Servicio:** OuiHeberg #75382 (`a31c7d6c`)
**Versión anterior:** v3.20.25 · **Versión desplegada:** **v3.21.1**
**Autorización:** expresa del propietario («Ejecuta el despliegue completo ahora»)

## 1. Ficheros transferidos (10, verificados por SHA-256 local = remoto)

| Fichero | Bytes | SHA-256 |
|---|---|---|
| `backend/calidad_escritor.py` | 18.384 | `78cc6f25aa5ea855…` |
| `backend/calidad_literaria.py` | 19.764 | `c9323ddbe7773558…` |
| `backend/i18n.py` | 77.220 | `4906558a3eb35e5b…` |
| `frontend/escritor.js` | 86.083 | `a1c2e20c48104d61…` |
| `frontend/style.css` | 127.517 | `1823ca011b709e83…` |
| `frontend/idiomas/es.json` | 78.960 | `92387ae2f20d578a…` |
| `frontend/idiomas/ca.json` | 78.288 | `4c774bad67a51046…` |
| `frontend/idiomas/en.json` | 74.826 | `76825f82e2be74aa…` |
| `version.txt` | 7 | `2b233679bff7037e…` (3.21.1) |
| `backend/version.txt` | 7 | `2b233679bff7037e…` (3.21.1) |

Método: SFTP, **una operación por sesión** (convención del procedimiento
documentado), verificación por descarga + SHA-256 tras cada fichero. Los 10
subieron al primer intento. **`app.py` NO se transfirió** (sin cambios: mismo
SHA `5c55e97f…` que producción, comprobado antes y después).

## 2. Copias de seguridad

- `versiones/paquete_v3.21.1-20261124/comparacion-produccion/`: los 10 ficheros
  reales de producción (v3.20.25) descargados el 24/11 antes de subir —reversión
  byte a byte—.
- `versiones/backup-pre-NoAISLOP-panel-20261123/`: intacto (16/16 OK verificado).
- `versiones/paquete_v3.21.1-20261124/MANIFIESTO-SHA256.txt`: 11 entradas.

## 3. Reinicio

**Un solo reinicio**, hecho por el propietario en OuiPanel a las 05:3x del
24/11/2026. Sin segundo reinicio.

## 4. Comprobaciones (todas ejecutadas tras el reinicio)

| Comprobación | Resultado |
|---|---|
| `/health` | **200 · `{"status":"ok","version":"3.21.1"}`** |
| Portada `/` | 200 · 91.615 B |
| `/style.css` · `/script.js` · `/escritor.js` | 200 · 127.517 / 307.959 / 86.083 B (los nuevos) |
| `/idiomas/es.json` · `ca.json` · `en.json` | 200 · 78.960 / 78.288 / 74.826 B |
| `/manual/index.html` · `/manifest.webmanifest` | 200 |
| `/sitemap.xml` | 200 · XML válido, 2 URLs públicas, sin `:3276` (también con `X-Forwarded-Host` inyectado) |
| `/robots.txt` | 200 · `Sitemap: https://libraryds.duckdns.org/sitemap.xml` |
| Código nuevo VIVO | `/escritor.js` servido contiene los marcadores `NOAISLOP-PANEL` (2); `/idiomas/es.json` contiene `esc_calidad_defectos_titulo` y `esc_calidad_valora_titulo`; `/idiomas/ca.json` contiene «Poden ser intencionades» |
| Rutas privadas | `/api/usuarios`, `/api/admin/estado`, `/api/estado`, `/api/documentos`, `/datos/usuarios.json`, `/api/novedades/historial` → **401 todas** |
| `POST /api/auth/nombre` sin sesión | **401** (ruta viva y protegida) |
| `POST /api/escritor/ia/consulta` sin sesión | **401** (ruta viva y protegida) |
| Integridad final | **10/10** ficheros remotos coinciden con el manifiesto; `app.py` = `5c55e97f…` (331.445 B, intacto) |

Peticiones de verificación con `User-Agent: LDS-VERIFICACION-V3.21.1` (05:36 h):
portada, sitemap y manual, todas 200.

## 5. Pendiente de comprobar por el propietario (requiere sesión real)

El panel «Pueden ser intencionados» con una consulta IA real: entrar en
LibraryDS → Escritor → Asistente → una consulta, y revisar la nota de calidad
(mejoras aplicadas + señaladas). Cubierto en local con 75/75 (backend) y 41/41
(frontal).

## 6. Reversión (si hiciera)

Subir los 10 ficheros de `comparacion-produccion/` (mismo bucle SFTP + SHA) y
**un solo reinicio**. No hace falta reinstalar nada.