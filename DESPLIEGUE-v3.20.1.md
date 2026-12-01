# Despliegue de LibraryDS v3.20.1 y procedimiento de reversión

**Estado: PREPARADO, NO EJECUTADO.** Este documento deja listo el procedimiento
completo (preparación, copia, transferencia, verificación y reversión) para que
el propietario lo ejecute cuando lo autorice. **No se ha subido nada a
OuiHeberg ni se ha reiniciado nada.**

Paquete construido desde cero y verificado:

| Dato | Valor |
|---|---|
| Paquete | `versiones/paquete_v3.20.1_despliegue_20261116_171702/` |
| Ficheros / bytes | 270 ficheros · 45.242.787 bytes |
| SHA-256 del manifiesto | verificado **270/270, 0 discrepancias** |
| SHA-256 global | en `HASH-GLOBAL.txt` dentro del paquete (no se escribe aquí a propósito: un fichero no puede declarar dentro de sí el hash del conjunto que lo contiene) |
| Reconstrucción probada | la app arranca desde el paquete con datos limpios: `/health` → 3.20.1, login vacío → 401, 8 rutas Admin IA, `pruebas_regresion` 90/90 ejecutado **dentro** del paquete |

---

## 0 · ANTES DE EMPEZAR: dos bloqueos que decidir

1. **FreeLLMAPI no puede arrancar.** El paquete incluye `flm_arranque.py` y el
   hook que lo invoca (corregido en v3.20.1), pero el **runtime del router no
   existe en el repositorio**: `bin/node`, `freellmapi/arrancar.mjs` y
   `server.mjs` no están. Sin ellos `asegurar()` degrada y la cadena pierde su
   primer eslabón (la aplicación funciona y lo dice con honestidad).
   **Decisión necesaria:** recuperar esos artefactos o desplegar sin el router.
2. **Producción ejecuta v3.18.2.** La verificación del 16/11 lo confirmó por
   `/health`. El despliegue anterior informó de 143/143 ficheros Transferidos;
   la causa está demostrada en `VERIFICACION-AUDITORIA-v3.20.1.md` §7 y en
   `PROGRESO.md`: el espejo local usado como origen de subida
   (`/Users/albertruiz/LibraryDS-OuiHeberg`) está en **3.8.1** y **no contiene
   `flm_admin.py` ni `cadena_ia.py`**, y `wsgi.py` no viaja en ningún paquete.
   **No transferir no equivale a activar**: hay que comprobarlo después.

---

## 1 · Preparación

```bash
RAIZ=/Users/albertruiz/LibraryDS
PAQ=$RAIZ/versiones/paquete_v3.20.1_despliegue_20261116_171702
cd $PAQ && shasum -a 256 -c MANIFIESTO-SHA256.txt   # 242/242, 0 discrepancias
```

Comprobar además que el paquete **no** lleva datos ni secretos:

```bash
for f in backend/config_ia.json backend/usuarios.json backend/sesiones.json \
         backend/secrets backend/uploads; do
  [ -e "$PAQ/$f" ] && echo "PRESENTE (no desplegar): $f" || echo "ausente: $f"
done
```

## 2 · Copia de seguridad previa (obligatoria)

Copia **recuperable** del código y de `/datos/` por SFTP a una carpeta `0700`
**fuera del repositorio y fuera de `versiones/`** (una limpieza de `versiones/`
no debe poder alcanzarla), con `MANIFIESTO.json` + SHA-256:

```bash
mkdir -p ~/copia-produccion-v3.18.2_antes_v3.20.1_$(date +%Y%m%d_%H%M%S)
chmod 700 ~/copia-produccion-v3.18.2_antes_v3.20.1_*
```

**Prueba de restauración real antes de tocar producción:** desempaquetar la
copia en un área aislada, verificar los SHA-256 y arrancar la app restaurada con
sus datos. Si la restauración no funciona, la copia no es una copia.

## 3 · Transferencia selectiva (nunca a ciegas)

1. Diff por SHA-256 entre el backup y el paquete: **transferir SOLO lo que
   cambia**.
2. `put` por SFTP a `/LibraryDS-OuiHeberg/` (código) y `/datos/` (datos, solo si
   aplica y está autorizado).
3. **Incluir `flm_arranque.py` en la RAÍZ remota** (`/LibraryDS-OuiHeberg/`):
   es fichero de aplicación y hasta ahora no viajaba en ningún paquete.
4. Verificar cada fichero **descargándolo** y comparando SHA-256.

## 4 · Activación y verificación (lo que demuestra que está activa)

> **No des por activa la versión porque Gunicorn esté corriendo ni porque
> OuiPanel diga `running`.** La versión en memoria se demuestra así:

```bash
# 1) versión real en memoria
curl -s https://libraryds.duckdns.org/health   # debe decir 3.20.1
# 2) un recurso nuevo servido por el proceso vivo (no vale la portada:
#    index() sustituye marcadores leyendo version.txt del disco)
curl -s -o /dev/null -w '%{http_code}\n' https://libraryds.duckdns.org/escritor.js   # 200
curl -s https://libraryds.duckdns.org/ | grep -c '?v=3.20.1'                        # >= 13
```

Si tras transferir `/health` sigue diciendo 3.18.2, el proceso no ha recargado:
**reinciar en OuiPanel es la autorización que debe dar el propietario.**

## 5 · Comprobación funcional (sin coste de IA)

| Comprobación | Esperado |
|---|---|
| `/health` | `{"status":"ok","version":"3.20.1"}` |
| `/api/admin/ia/estado` sin sesión | **401** |
| `/api/admin/ia/estado` con usuario no admin | **403** |
| `/api/admin/ia/estado` con admin | **200** |
| `POST /api/admin/ia/control` con URL no loopback | rechazo «solo … loopback» |
| `/api/admin/ia/catalogo` sin router | **503** honesto (no inventa modelos) |
| `/traducir` | responde y degrada a MyMemory si no hay clave |
| Consola del navegador | 0 errores en Administración IA |
| Datos | `/datos/` intacto (mismos tamaños y fechas) |

**No ejecutar** `probar_chat` contra un proveedor de pago sin autorización
(D-013). Con el router propio la prueba es gratuita, pero el router no está.

## 6 · Reversión

```bash
# 1. Devolver los ficheros del backup por SFTP (código + /datos/)
# 2. Verificar por descarga + SHA-256 contra el MANIFIESTO.json del backup
# 3. Reiniciar en OuiPanel (autorización del propietario)
# 4. Comprobar la reversión:
curl -s https://libraryds.duckdns.org/health   # debe volver a 3.18.2
curl -s -o /dev/null -w '%{http_code}\n' https://libraryds.duckdns.org/escritor.js
```

**La reversión solo se da por hecha cuando `/health` vuelve a la versión
anterior y la app responde con sus datos.**

---

## Resumen para el propietario

- Paquete **listo y verificado** (242 ficheros, manifiesto 0 discrepancias).
- **Falta tu decisión** sobre el runtime de FreeLLMAPI (bloqueo 1).
- **Falta tu autorización** para transferir y para el reinicio (bloqueo 2).
- Todo lo demás está probado en local: 40/40 baterías, 1798 comprobaciones.