# Registro de despliegue — LibraryDS v3.12.0 en OuiHeberg (#75382)

**Fecha:** 10 de noviembre de 2026 · **Versión desplegada:** 3.12.0
**Versión anterior en producción:** 3.8.1 · **Autorización:** expresa del
propietario en la conversación (despliegue de v3.12.0).

---

## 1. Estado inicial comprobado

| Comprobación | Resultado |
|---|---|
| `/health` por HTTPS | `{"status":"ok","version":"3.8.1"}` |
| `/health` por IP:3276 | `{"status":"ok","version":"3.8.1"}` |
| Estructura remota | `/LibraryDS-OuiHeberg/` (código) · `/datos/` (usuarios, sesiones, uploads) |
| Módulos de backend en el servidor | 14 ficheros: **faltaban `editorial_analisis.py` y `literario_analisis.py`**, que `app.py` importa de forma obligatoria |

Ese último punto era un riesgo real de caída del servicio: se detectó **antes**
de subir nada y se corrigió el paquete (ver §2).

## 2. Paquete transferido

Paquete: `versiones/paquete_v3.12.0_20261110_231530/`
(12 ficheros + `MANIFIESTO.json` con SHA-256 y ruta remota de cada uno).

| Fichero | Ruta remota | Bytes | MD5 remoto == MD5 paquete |
|---|---|---|---|
| `backend/version.txt` | `/LibraryDS-OuiHeberg/backend/version.txt` | 7 | ✔ |
| `version.txt` | `/LibraryDS-OuiHeberg/version.txt` | 7 | ✔ |
| `frontend/idiomas/en.json` | `/LibraryDS-OuiHeberg/frontend/idiomas/en.json` | 44.506 | ✔ |
| `frontend/idiomas/ca.json` | `/LibraryDS-OuiHeberg/frontend/idiomas/ca.json` | 46.547 | ✔ |
| `frontend/idiomas/es.json` | `/LibraryDS-OuiHeberg/frontend/idiomas/es.json` | 46.989 | ✔ |
| `frontend/index.html` | `/LibraryDS-OuiHeberg/frontend/index.html` | 50.860 | ✔ |
| `backend/i18n.py` | `/LibraryDS-OuiHeberg/backend/i18n.py` | 57.981 | ✔ |
| `backend/literario_analisis.py` (**nuevo**) | `/LibraryDS-OuiHeberg/backend/literario_analisis.py` | 60.277 | ✔ |
| `frontend/style.css` | `/LibraryDS-OuiHeberg/frontend/style.css` | 85.455 | ✔ |
| `backend/editorial_analisis.py` (**nuevo en el servidor**) | `/LibraryDS-OuiHeberg/backend/editorial_analisis.py` | 96.857 | ✔ |
| `backend/app.py` | `/LibraryDS-OuiHeberg/backend/app.py` | 206.160 | ✔ |
| `frontend/script.js` | `/LibraryDS-OuiHeberg/frontend/script.js` | 206.485 | ✔ |

**No transferido a propósito:** `backend/pruebas_literario.py` (las pruebas no
van al servidor) ni ningún fichero de `/datos/`.

Método: una operación por sesión SFTP (el servidor corta la conexión si se
encadenan), verificación de tamaño remoto en la misma sesión y verificación de
contenido por **descarga + MD5** en sesiones apartes. **12 de 12 correctos.**

## 3. Copia de seguridad previa

`versiones/copia_produccion_3.8.1_antes_v3.12.0_20261110_231655/`
(10 ficheros descargados tal y como estaban en producción, con sus MD5):

| Fichero | Bytes | MD5 |
|---|---|---|
| `backend/app.py` | 192.448 | b09264d5db6a… |
| `backend/i18n.py` | 38.912 | 5da8f210fcee… |
| `backend/version.txt` | 6 | 96e55cef081b… |
| `frontend/index.html` | 48.644 | bc2438541d28… |
| `frontend/style.css` | 82.349 | 174e876da814… |
| `frontend/script.js` | 194.552 | 562bf272d22f… |
| `frontend/idiomas/es.json` | 43.494 | 756b054860b7… |
| `frontend/idiomas/ca.json` | 43.089 | 4388e4a6fa8a… |
| `frontend/idiomas/en.json` | 41.117 | 3b355f540de2… |
| `version.txt` | 6 | 96e55cef081b… |

Reversión: subir de nuevo estos ficheros por SFTP y reiniciar (o «Volver a esta
versión» de OuiPanel). No hay migraciones: la reversión es solo de ficheros.

## 4. Activación

- El **frontal** (HTML, CSS, JS, idiomas) se sirve desde disco en cada petición:
  quedó activo en el momento de la subida.
- El **backend** (`app.py`, `i18n.py`, `literario_analisis.py`,
  `editorial_analisis.py`) requiere reinicio: lo pulsó el propietario en
  OuiPanel. Comprobado: `/literario_ia` pasó de **401** (código viejo, ruta no
  pública) a **200** (código nuevo).

## 5. Verificaciones realizadas en producción

| Comprobación | Resultado |
|---|---|
| `/health` versión | **`{"status":"ok","version":"3.12.0"}`** |
| Página principal | 200, `<title>LibraryDS - Análisis Literario</title>` |
| Recursos con caché-busting | `style.css?v=3.12.0`, `script.js?v=3.12.0`, `i18n.js?v=3.12.0`, `auth.js?v=3.12.0` |
| `style.css` servido | 200, 85.455 B (idéntico al local) |
| `POST /literario_ia` sin sesión | **200** (ruta pública, como `/analyze_ia`) |
| `POST /analyze_ia` (motor compartido) sin sesión | 200; con IA no disponible responde `motivo: no_disponible` y publica el checklist local: «IA no disponible en este entorno: análisis completado solo con el motor local» |
| `/datos/` intacto | `usuarios.json` 690 B (8-nov), `config_ia.json` 29 B, `eventos_seguridad.json` 594 B, `free_prueba.json` 7.804 B, `sesiones.json` 6.635 B, `uploads/` con los mismos ficheros y fechas |
| `/datos/` no modificado | confirmado por tamaños y fechas idénticas antes y después |

## 6. Pendiente de verificar (documentado, no inventado)

1. **IA literaria en producción**: el servidor no tiene clave de Step 5. El
   código nuevo la acepta en la variable de entorno `LDS_NVIDIA_CLAVE`. La
   clave **no se ha copiado al repositorio ni a ningún fichero del proyecto**
   (existe solo en `~/Desktop/nvidia.txt` del propietario; verificada su forma
   sin mostrar su valor). Para activarla hay que añadir **una sola variable**
   al comando de arranque de OuiPanel, sin cambiar nada más.
2. **Flujo completo de la interfaz** (cargar documento → Preparar análisis →
   panel Literario → detalle enriquecido → idiomas): requiere inicio de sesión;
   credenciales pendientes de recibir.
3. **Módulos ajenos** (Corrección, Traducción, OCR): sus endpoints exigen
   sesión; se verificarán con el mismo inicio de sesión.

### 6.1 Servidor real de aplicación (comprobado, no supuesto)

| Dato | Valor comprobado |
|---|---|
| Servidor HTTP | `Server: gunicorn` (por `curl -I` al puerto 3276; el proxy HTTPS devuelve `openresty`) |
| Directorio de trabajo de gunicorn | `/.gunicorn/` en el chroot (se regeneró en el reinicio) |
| Implicación | Cualquier cambio en `backend/*.py` exige reinicio desde OuiPanel |

### 6.2 Instrucción exacta para activar la IA en producción

En OuiPanel → servicio #75382 → **Comando de arranque**, añadir únicamente la
variable `LDS_NVIDIA_CLAVE` (el valor se pega del fichero del propietario;
**no** se escribe en el repositorio ni en los ficheros del servidor):

```
cd /home/container/LibraryDS-OuiHeberg && PORT=3276 LDS_DATOS=/home/container/datos LDS_NVIDIA_CLAVE=<clave> python3.13 -m gunicorn --bind 0.0.0.0:3276 --workers 1 --threads 4 --timeout 180 wsgi:application
```

El resto del comando y las demás variables quedan **intactas**. Después,
reiniciar solo LibraryDS.

### 6.3 Límite operativo conocido (gunicorn `--timeout 180`)

La lectura de Step 5 tarda entre ~35 s (textos cortos) y ~300 s (manuscritos
largos, medido en el motor). Como gunicorn se levanta con `--timeout 180`, una
petición que tarde más de 180 s la corta el trabajador. Consecuencia práctica
para la verificación: la IA se probará primero con el documento de referencia
completo; si el servidor la corta, quedará documentado como límite conocido del
comando de arranque (subir el `--timeout` es decisión del propietario, no un
cambio que yo introduzca sin autorización).

## 7. Notas de operación

- El arranque en producción es `python3.13 wsgi.py` (Flask), no gunicorn: un
  solo proceso, por lo que **cualquier cambio en `backend/*.py` requiere
  reinicio** desde OuiPanel.
- Incidencia conocida y **fuera de este despliegue** (instrucción expresa):
  `ocr-profundo.js` responde 401/404 porque no está en `ESTATICOS_PERMITIDOS`.
- Versión local y de producción sincronizadas en **3.12.0**.

---

# Ampliación v3.13.0 — clave NVIDIA desde fichero privado (VERIFICADA EN PRODUCCIÓN)

**Fecha:** 11 de noviembre de 2026 · **Reinicio:** realizado por el propietario
en OuiPanel tras la transferencia.

## Secreto instalado (sin exponerlo en ningún momento)

| Elemento | Estado |
|---|---|
| Ruta | `/datos/secrets/lds_nvidia_key` |
| Permisos | directorio `drwx------` (0700) · fichero `-rw-------` (0600) |
| Integridad | 70 B, **MD5 idéntico** al original del propietario (comparado por huella) |
| Exposición | la clave se transfirió con `put` directo desde el fichero original: **no pasó por ningún comando registrado, no se imprimió, no está en el repo ni en los paquetes** |
| Resto de `/datos/` | intacto (usuarios, sesiones, config, eventos, uploads) |

## Paquete transferido y verificado

6 ficheros, **6/6 con MD5 idéntico**: `backend/clave_nvidia.py` (nuevo),
`backend/editorial_analisis.py`, `backend/literario_analisis.py`,
`backend/version.txt`, `version.txt`, `frontend/index.html`.
Paquete: `versiones/paquete_v3.13.0_20261111_010041/`.

## Verificación REAL de NVIDIA en producción

| Comprobación | Resultado |
|---|---|
| `/health` | `{"status":"ok","version":"3.13.0"}` |
| `POST /literario_ia` (texto narrativo) | **IA ACTIVA**: `motivo: null`, respuesta en 85,2 s (1 intento), valoración, registro «neutro», voz narrativa, personajes ['Clara','Iker'], 3 fortalezas con citas del manuscrito, 3 riesgos, contraste «2 de 3 aspectos comparados coinciden» |
| `POST /analyze_ia` (texto editorial) | **IA ACTIVA**: `motivo: null`, puntuación sugerida 6, respuesta en 79,2 s |
| Clave en respuestas HTTP | **0 coincidencias** en `/`, `/style.css`, `/idiomas/es.json`, `/i18n.js`, `/literario_ia`, `/analyze_ia` |
| Clave en mensajes de error | **0 coincidencias** (401 de rutas protegidas y ruta inexistente) |
| Análisis local sin regresión | `/literario_ia` sigue devolviendo el contraste local-IA; `/analyze_ia` con texto largo responde 200 en 21,9 s |
| Aplicación | `/` → 200 (50.860 B) con `script.js?v=3.13.0` (caché invalidada) |
| Secreto en el servidor tras la verificación | intacto, 70 B, 0600 |

**Conclusión: LibraryDS v3.13.0 correctamente instalada y verificada en
producción con la clave real.**
