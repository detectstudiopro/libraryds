# REGISTRO DE DESPLIEGUE — LibraryDS v3.23.4 (Google ya puede leer el sitemap)

**Fecha:** 26 de noviembre de 2026 · **Servicio:** OuiHeberg #75382 (`a31c7d6c`)
**Versión anterior:** v3.23.3 · **Versión desplegada:** **v3.23.4**
**Autorización:** expresa del propietario («despliega»). Misión: Search Central
llevaba desde el 21/11 con «No se ha podido obtener» el sitemap.

## 1. Ficheros transferidos (4, verificados por SHA-256 local = remoto)

| Fichero | Bytes | SHA-256 |
|---|---|---|
| `backend/app.py` | 337.813 | `2912b1064e5653fd…` |
| `CHANGELOG.md` | 129.599 | `d10fc9c9ff4f62cd…` |
| `version.txt` | 7 | `add833ba90264dda…` (3.23.4) |
| `backend/version.txt` | 7 | `add833ba90264dda…` (3.23.4) |

Método: SFTP, una operación por sesión, verificación por descarga + SHA-256
tras cada fichero. **4/4 al primer intento**, reverificados tras el reinicio
(**4/4 = manifiesto**). `app.py` solo cambia en `robots_txt` y `sitemap_xml`.

## 2. Copias de seguridad

- `versiones/paquete_v3.23.4-20261126/comparacion-produccion/`: los 4 ficheros
  reales de producción (v3.23.3) —reversión byte a byte—.

## 3. Reinicio

**Un solo reinicio**, hecho por el propietario en OuiPanel a las ~17:00 del
26/11/2026. Antes del reinicio, `/health` ya decía 3.23.4 (lee `version.txt`
del disco) pero el `robots.txt` servido **seguía teniendo el `Disallow: /`**
(Gunicorn mantenía el código anterior en memoria): quedó demostrado que el
reinicio era necesario.

## 4. La causa raíz (verificada antes de tocar nada)

El sitemap estaba **perfecto** desde todos los ángulos medibles: XML válido,
HTTPS con cadena completa, sin redirecciones, 200 para Googlebot, accesible
desde una tercera red. El fallo era **exclusivo de Google**, y la causa era
nuestro `robots.txt`:

```
User-agent: *
Disallow: /            ← negaba TODO el sitio
...
Allow: /sitemap.xml$   ← la excepción que el rastreador de sitemaps de Google
                          no respeta: se queda con el bloqueo
```

Resultado: Search Central devolvía «No se ha podido obtener» desde el 21/11.

## 5. Comprobaciones (ejecutadas tras el reinicio)

| Comprobación | Resultado |
|---|---|
| `/health` | **200 · `{"status":"ok","version":"3.23.4"}`** |
| `robots.txt` **sin `Disallow: /`** | **confirmado** |
| Rutas privadas denegadas de forma expresa | `/api/`, `/datos/`, `/backend/`, `/uploads/`, `/secrets/`, `/config/`, `/freellmapi/`, `/herramientas/`, `/versiones/`, `/despliegue/`, `/resultados-ocr/`, `/__pycache__/` (12) |
| `Allow: /sitemap.xml$` · `Allow: /$` · línea `Sitemap:` | presentes |
| `sitemap.xml` con `<lastmod>` | **2/2 URLs** con fecha 2026-11-26 |
| Públicas (`/`, `/manual/index.html`, CSS, JS, diccionarios, manifest) | **200** todas |
| Privadas (`/api/usuarios`, `/api/admin/estado`, `/api/admin/correo/automatico`, `/datos/usuarios.json`, `/backend/app.py`, `POST /api/auth/nombre`) | **401** todas |
| Googlebot (sitemap, robots, portada, manual) | **200** todas |
| Integridad | **4/4** ficheros remotos = manifiesto |

Peticiones de verificación con `User-Agent: LDS-VERIFICACION-V3.23.4` (17:03 h).

## 6. Pendiente del propietario (30 segundos)

Search Central → **Sitemaps** → «Añadir un sitemap» → escribir `sitemap.xml` →
**ENVIAR**. La fila **nueva** debe quedar en «Correcto» con **2 páginas
descubiertas**. La fila del 21/11 queda como histórico del fallo.

Opcional después: «Inspección de URLs» sobre `https://libraryds.duckdns.org/` y
`https://libraryds.duckdns.org/manual/index.html` → **«Solicitar indexación»**.

## 7. Reversión (si hiciera)

Subir los 4 ficheros de `comparacion-produccion/` (mismo bucle SFTP + SHA) y
**un solo reinicio**. No hace falta reinstalar nada.