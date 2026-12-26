# REGISTRO DE DESPLIEGUE — LibraryDS v3.20.24 (carrera de concurrencia OAuth)

**Fecha:** 22 de noviembre de 2026 · **Servicio:** OuiHeberg #75382 (`a31c7d6c`)
**Misión:** «Resolver carrera de concurrencia OAuth» · **Autorización:** expresa del
propietario («despliega»).

## 1. Desplegado (5 ficheros, verificados por SHA-256 local = remoto)

| Fichero | Bytes | SHA-256 |
|---|---|---|
| `backend/auth.py` | 63.009 | `d32efc5b6e537912…` |
| `backend/app.py` | 328.157 | `df1b1d88ba272a5a…` |
| `version.txt` | 7 | `772cd078d0c4c90a…` (3.20.24) |
| `backend/version.txt` | 7 | `772cd078d0c4c90a…` (3.20.24) |
| `CHANGELOG.md` | 111.934 | `a1d9bc79bc461a65…` |

Nada más: ni frontal, ni datos, ni configuración, ni robots/sitemap, ni otros
proyectos. `backend/pruebas_auth_oauth.py` **no** se sube (es batería local).

## 2. Copia de seguridad previa

`versiones/BACKUP-PRE-V3.20.24-20261122/` con los 5 ficheros anteriores descargados
de producción (SHA-256 en el propio registro de subida).

## 3. El cambio

La identidad de la cuenta pasa a ser su `id` (estable) en lugar de su nombre
(mutable): `renombrar_usuario(..., id_cuenta=...)` acepta como «ya es el suyo» el
nombre que ocupa la propia cuenta y busca la cuenta por `id` si el nombre ya no
existe; `_cuenta_sesion()` resuelve por `usuario_id` cuando el nombre de la sesión
está obsoleto. Detalle y pruebas en
`versiones/CARRERA-OAUTH-001/INFORME.md` y `REGRESION-COMPLETA.txt`.

## 4. Reversión

Subir de vuelta los 5 ficheros de `versiones/BACKUP-PRE-V3.20.24-20261122/` (uno por
sesión, verificar SHA-256) y **un solo reinicio**. No hace falta reinstalar.

## 5. Estado

- **Antes del reinicio**: `/health` → 3.20.24 (lee `version.txt` del disco), portada
  200, robots 200, sitemap 200, manual 200, `POST /api/auth/nombre` sin sesión → 401.
  El código Python en memoria sigue siendo el anterior: el arreglo se activa con el
  reinicio.
- **Reinicio**: pendiente del clic del propietario en OuiPanel (Consola →
  «Reiniciar»). Un único reinicio.

## 5. Estado tras el reinicio (22/11/2026 01:46)

El propietario reinició el servicio en OuiPanel. Comprobado:

| Comprobación | Resultado |
|---|---|
| `/health` | **200 · `{"status":"ok","version":"3.20.24"}`** |
| Portada `/` | 200 · 91.629 B |
| `/robots.txt` | 200 · 466 B |
| `/sitemap.xml` | 200 · XML válido con las 2 URLs |
| `/manual/index.html` | 200 · 37.000 B |
| Frontend (`style.css`, `script.js`, `idiomas/ca.json`, `img/icono-32.png`, `manual/dic_manual.js`) | 200 todos |
| Rutas privadas (`/api/admin/estado`, `/api/estado`, `/api/usuarios`, `/api/documentos`, `/api/novedades/historial`, `/datos/usuarios.json`) | **401 todas** |
| `POST /api/auth/nombre` sin sesión | 401 · `{"error":"acceso sin autenticar"}` (ruta viva y protegida) |
| Ficheros desplegados (descarga independiente tras el reinicio) | **5/5 idénticos** al paquete verificado |
| SEO (robots, sitemap, portada, manual) | intacto |

Peticiones de verificación enviadas con `User-Agent: LDS-VERIFICACION-V3.20.24`
(01:46 h): deben aparecer en la Consola de OuiPanel con el formato
`IP · fecha · "GET /ruta HTTP/1.1" · 200 · "LDS-VERIFICACION-V3.20.24"`.

**No verificado desde aquí** (requiere sesión de usuario en producción): el
renombrado en sí. Está cubierto en local con el **mismo código**: 206/206 en
`pruebas_auth_oauth` (grupos 7.3 y 7.7), incluido el control negativo con el
código original.
