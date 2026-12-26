# REGISTRO DE DESPLIEGUE — LibraryDS v3.22.1 (hora de Barcelona)

**Fecha:** 24 de noviembre de 2026 · **Servicio:** OuiHeberg #75382 (`a31c7d6c`)
**Versión anterior:** v3.22.0 · **Versión desplegada:** **v3.22.1**
**Autorización:** expresa del propietario («despliega»). Petición de origen: «la
hora debe ser la de Barcelona».

## 1. Ficheros transferidos (7, verificados por SHA-256 local = remoto)

| Fichero | Bytes | SHA-256 |
|---|---|---|
| `backend/correo_novedades_auto.py` | 22.808 | `c5ce4fc72d95c8ae…` |
| `frontend/auth.js` | 107.508 | `8c891981ebbb1b69…` |
| `frontend/idiomas/es.json` | 80.503 | `c94b419cc44ac893…` |
| `frontend/idiomas/ca.json` | 79.805 | `75e83e2344d8d5fc…` |
| `frontend/idiomas/en.json` | 76.246 | `32ee253a9da8ff9a…` |
| `version.txt` | 7 | `08842eac2718502d…` (3.22.1) |
| `backend/version.txt` | 7 | `08842eac2718502d…` (3.22.1) |

Método: SFTP, una operación por sesión, verificación por descarga + SHA-256
tras cada fichero. **7/7 al primer intento**, reverificados tras el reinicio
(**7/7 = manifiesto**). `app.py` **no viajó** (sigue `313ccbbe…`, el de
v3.22.0): el arreglo no necesita rutas nuevas.

## 2. Copias de seguridad

- `versiones/paquete_v3.22.1-20261124/comparacion-produccion/`: los 7 ficheros
  reales de producción (v3.22.0) descargados antes de subir —reversión byte a
  byte—. Sin aplicar la reversión, el comportamiento sería el anterior (hora
  del servidor), no un fallo.
- Previos intactos: `paquete_v3.22.0-20261124/`, `paquete_v3.22.1` no sobrescribe
  nada anterior.

## 3. Reinicio

**Un solo reinicio**, hecho por el propietario en OuiPanel a las ~23:3x del
24/11/2026. El hilo programador se recargó con el proceso.

## 4. Comprobaciones (ejecutadas tras el reinicio)

| Comprobación | Resultado |
|---|---|
| `/health` | **200 · `{"status":"ok","version":"3.22.1"}`** |
| Portada · style.css · script.js | 200 (91.633 / 127.517 / 307.959 B) |
| `/auth.js` | 200 · 107.508 B · con la zona horaria servida |
| `/idiomas/{es,ca,en}.json` | 200 · clave `srv_auto_zona` servida («Zona horaria» / «Zona horària») |
| `GET /api/admin/correo/automatico` sin sesión | **401** (ruta viva y protegida) |
| Rutas privadas (`/api/usuarios`, `/api/admin/estado`) · `POST /api/auth/nombre` | **401** todas |
| SEO | sitemap 200 · XML con las 2 URLs · robots 200 con `Sitemap:` sin puerto |
| Integridad | **7/7** ficheros remotos = manifiesto |
| Configuración del correo | intacta: **activa · 22:18 · cada 3 días · catalán** |

Peticiones de verificación con `User-Agent: LDS-VERIFICACION-V3.22.1` (23:33 h):
portada y sitemap, 200.

## 5. Efecto de la corrección

La horaconfigurada por el propietario (22:18) pasa a interpretarse como **hora
de Barcelona**: 22:18 Barcelona = 21:18 UTC. Como a la hora de desplegar esa
hora ya había pasado hoy, el primer envío automático cae **mañana 25/11 a las
22:18 de Barcelona**, y después cada 3 días. Con el cambio de hora, la norma UE
mantiene la salida a la misma hora de Barcelona (CET/CEST).

## 6. Pendiente de comprobar por el propietario (sesión de administrador)

1. Abrir **Administración → Correo**: el bloque debe mostrar **«Zona horaria:
   Barcelona»** y el próximo envío en hora de Barcelona.
2. **«Envia prova al meu correu»**: un correo real con las novedades de la
   versión en curso, en catalán.

## 7. Reversión (si hiciera)

Subir los 7 ficheros de `comparacion-produccion/` (mismo bucle SFTP + SHA) y
**un solo reinicio**.