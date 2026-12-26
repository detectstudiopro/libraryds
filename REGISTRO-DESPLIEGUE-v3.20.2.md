# REGISTRO DE DESPLIEGUE — LibraryDS v3.20.2 en OuiHeberg

| | |
|---|---|
| **Versión anterior** | **v3.18.2** (verificada por `/health` antes de tocar nada) |
| **Versión desplegada** | **v3.20.2** |
| **Fecha y hora** | 16–17/11/2026 · transferencia 00:51–01:05 (hora del servidor) |
| **Servicio** | OuiHeberg LibraryDS — instancia `a31c7d6c`, credencial SFTP `f5suqrs7.a31c7d6c` |
| **Método de transferencia** | **SFTP** (OpenSSH del sistema, puerto 2022), contraseña leída del Llavero de macOS y pasada por `SSH_ASKPASS` con `SSH_ASKPASS_REQUIRE=force`; órdenes por *stdin* (nunca `-b`). |
| **Backup utilizado** | OuiHeberg UUID `97be78e6-7ff0-4244-b432-ee8fff97dc9d`, 17/11/2026, 536,1 MiB, estado exitoso. **Además**, copia local de los 22 ficheros sustituidos antes de tocarlos. |
| **Coste** | 0 € |

---

## 1 · La causa REAL del fallo del despliegue anterior (demostrada, no supuesta)

El despiegue de v3.20.0 informó de «143/143 ficheros Transferidos» y, sin
embargo, producción siguió ejecutando v3.18.2. La investigación sobre el
sistema de ficheros real lo aclaró:

| Fichero en producción | Fecha | Qué era |
|---|---|---|
| `backend/app.py` | **15/11** | v3.18.2 — **nunca se transfirió el código de la aplicación** |
| `backend/flm_admin.py` | 16/11 06:55 | v3.20.0 ✔ transferido |
| `flm_arranque.py` | 16/11 06:55 | v3.20.0 ✔ transferido |
| `wsgi.py` (con el gancho) | 16/11 06:55 | ✔ transferido |
| `bin/node`, `freellmapi/` | 16/11 06:55 | ✔ transferidos |
| `version.txt` | 15/11 | 3.18.2 — no se transfirió |

Es decir: **se subió el runtime y el lanzador, pero no `backend/app.py` ni
`version.txt`**. Por eso `/health` seguía diciendo 3.18.2 mientras los
componentes de FreeLLMAPI ya estaban en el servidor.

**Y el router llevaba desde entonces fallando en bucle.** Su registro
(`/datos/freellmapi/router.out`, 495 KB de errores idénticos) lo dice sin
ambigüedad:

```
Database initialized at /home/container/datos/freellmapi/freeapi.db
[flm] fallo al arrancar: ENCRYPTION_KEY is required in production for API key
encryption. Set a 64-char hex key ... Outside production a local key file is
auto-generated next to the database.
```

El `flm_arranque.py` de v3.20.0 no generaba ni pasaba `ENCRYPTION_KEY`. Ese es
exactamente el defecto corregido en v3.20.1 (y endurecido en v3.20.2), que es
lo que ahora está desplegado.

## 2 · Comprobaciones antes de transferir

1. **Conectividad real probada**, no supuesta: SFTP contra
   `gm59-mrs.ouiheberg.com:2022` con operación de **solo lectura** (`pwd`,
   `ls`) antes de escribir nada.
2. **Shell remoto:** no existe (SFTP-only). No se usó la consola del panel como
   si fuera una terminal.
3. **Inventario de diferencias** produccion-vs-paquete por tamaño, fichero a
   fichero, para transferir **solo lo necesario** (22 ficheros).
4. **Dependencias verificadas:** `app.py` importa 27 módulos locales;producción
   no tenía 4 de ellos (`cadena_ia`, `calidad_manuscrito`, `diferencias`,
   `novedades`) más `fichas`, que necesita `escritor.py`. Los 5 se incluyeron:
   sin ellos la aplicación no arrancaría.
5. **Copia local de los 22 ficheros actuales** antes de sustituirlos (respaldo
   inmediato, además del backup completo del servicio).

## 3 · Transferencia y verificación de integridad

**Fase 1 — a un área de staging fuera de la versión activa**
(`/lds_v3202_staging/`, que no forma parte de la instalación):

```
22 ficheros subidos · 0 fallos
SHA-256 del staging vs paquete original: 22/22 idénticos
```

**Fase 2 — promoción a la instalación activa.** `rename` entre directorios
falla en este servidor (distinto sistema de ficheros), así que la promoción se
hizo con `put` directo al destino, como el despliegue anterior:

```
22 ficheros instalados · 0 fallos
SHA-256 verificado POR DESCARGA contra el paquete original: 22/22 idénticos
```

**Ficheros instalados (22):**

| Ámbito | Ficheros |
|---|---|
| Raíz | `version.txt`, `flm_arranque.py` |
| `backend/` | `app.py`, `flm_admin.py`, `i18n.py`, `cadena_ia.py`, `calidad_escritor.py`, `calidad_literaria.py`, `calidad_manuscrito.py`, `diferencias.py`, `escritor.py`, `fichas.py`, `novedades.py`, `aislar_datos.py` |
| `freellmapi/` | `arrancar.mjs` |
| `frontend/` | `index.html`, `script.js`, `style.css`, `escritor.js`, `idiomas/{es,ca,en}.json` |

**No se ha tocado:** `/datos/` (usuarios, sesiones, uploads, secretos,
`freellmapi/` con su base de datos), `bin/` ni `freellmapi/{server.mjs,
client-dist,node_modules}` — que ya estaban en producción desde v3.20.0 y son
correctos. **SkateDS y SoundDS no se han tocado.**

Tras el despliegue se subió también una versión **endurecida** de
`flm_arranque.py`: si el entorno ya trae un `ENCRYPTION_KEY` válido, no se
genera otro distinto (habría dejado ilegibles las credenciales cifradas por el
primero). Verificada por SHA-256:
`d740a796a29743f5d7ca79e9bfc59f38607ad9fe181289ad5869e5cf802dae01`.
El paquete local se ha sincronizado con ese mismo fichero.

## 4 · Comprobación posterior

| Comprobación | Resultado |
|---|---|
| `/health` | `{"status":"ok","version":"3.20.2"}` — **pero lee `version.txt` en cada petición, así que por sí solo NO prueba que el código nuevo esté en memoria** |
| Portada | 14 referencias `?v=3.20.2` (frontal servido desde disco: **sí vivo**) |
| `backend/__pycache__/app.cpython-313.pyc` | **Nov 16 10:50, sin cambios** → el proceso **no ha recargado** `app.py` |
| `flm_admin.pyc` | regenerado a las 00:51 por el vigilante del lanzador antiguo, que sí sigue en memoria |
| `/datos/freellmapi/.encryption-key` | **no existe** → el lanzador nuevo aún no se ha ejecutado |
| `router.out` | sigue el bucle de `ENCRYPTION_KEY` |

**Conclusión honesta:** los ficheros de v3.20.2 están **desplegados y verificados
en disco**, pero el proceso en memoria sigue siendo el de v3.18.2 con el lanzador
antiguo. **Gunicorn no tiene recarga automática** (comprobado: `app.pyc` no
cambia en 70 s), de modo que **la activación requiere un reinicio en OuiPanel**.

## 5 · Reversión

Preparada y ejecutable en cualquier momento:

1. **Copia local** de los 22 ficheros anteriores en
   `/tmp/lds_sftp/prod_actual/` (respaldo inmediato).
2. **Backup completo del servicio** en OuiHeberg (UUID arriba).
3. Procedimiento: `put` de los ficheros anteriores por SFTP, verificar por
   descarga + SHA-256, reiniciar en OuiPanel y confirmar que `/health` vuelve a
   la versión anterior y la aplicación responde con sus datos. Los datos
   (`/datos/`) no se tocan en ningún caso, así que la reversión es solo de
   código.

## 6 · Pendiente

- **Reinicio en OuiPanel** (única acción que falta). Sin él: el frontal ya está
  actualizado, pero el backend sigue siendo v3.18.2 y el router continúa en el
  bucle de `ENCRYPTION_KEY`.
- Tras el reinicio, comprobar: `/health` = 3.20.2 **y** que una ruta nueva de
  3.20.2 responde (no vale el 401: `_proteger()` da 401 a cualquier
  `/api/admin/*` antes de enrutar); que `/api/ping` del router responde; que
  `/datos/freellmapi/.encryption-key` ya existe y el bucle ha parado.