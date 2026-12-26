# Despliegue de LibraryDS v3.20.2 y procedimiento de reversión

**Estado: PREPARADO, NO EJECUTADO.** Procedimiento completo listo (preparación,
copia, transferencia, verificación y reversión) para que el propietario lo
ejecute cuando lo autorice. **No se ha subido nada a OuiHeberg ni se ha
reiniciado nada.**

Paquete construido **desde cero** (no reutiliza el anterior) y verificado.

> **Antes de empezar, lee el estado del disco** (`~/albertai-manteniment/estado_disco.txt`):
> el paquete incluye `bin/node` (~126 MB) y `freellmapi/` (~60 MB); la
> transferencia son unos 190 MB. Si el nivel no es `OK`, espera.

---

## 0 · Qué cambia respecto a v3.20.1

| Bloque | Antes | Ahora |
|---|---|---|
| Runtime FreeLLMAPI | **no existía** (bloqueado) | `bin/node` (linux-x64 ELF) + `freellmapi/` completo |
| Arranque | huérfano y con 4 defectos | verificado de extremo a extremo |
| Gestión de IA | catálogo + claves | proveedores, modelos con capacidades/límites, pruebas, sincronizar, **asignación por función** |
| Escritor / No AI Slop | 3 criterios | 12 criterios (solo señalan), motivos traducidos |

## 1 · Preparación y verificación del paquete

```bash
RAIZ=/Users/albertruiz/LibraryDS
PAQ=$(ls -d $RAIZ/versiones/paquete_v3.20.2_despliegue_* | tail -1)
cd $PAQ && shasum -a 256 -c MANIFIESTO-SHA256.txt      # 0 discrepancias
cat HASH-GLOBAL.txt
```

Comprobar que **no** viaja identidad de otra instalación:

```bash
for f in bin/node freellmapi/server.mjs freellmapi/arrancar.mjs \
         freellmapi/client-dist freellmapi/node_modules/bindings; do
  [ -e "$PAQ/$f" ] && echo "  presente (bien): $f" || echo "  AUSENTE (mal): $f"
done
for f in freellmapi/freeapi.db freellmapi/.encryption-key \
         freellmapi/freellmapi.token freellmapi/puerto-real.txt; do
  [ -e "$PAQ/$f" ] && echo "  PRESENTE (no desplegar): $f" || echo "  ausente (bien): $f"
done
for f in backend/config_ia.json backend/usuarios.json backend/secrets; do
  [ -e "$PAQ/$f" ] && echo "  PRESENTE (no desplegar): $f" || echo "  ausente (bien): $f"
done
```

Verificar que los binarios son para **Linux** (no macOS):

```bash
file $PAQ/bin/node                          # ELF 64-bit x86-64
file $PAQ/freellmapi/node_modules/better-sqlite3/build/Release/better_sqlite3.node
```

## 2 · Copia de seguridad previa (obligatoria)

Copia **recuperable** del código y de `/datos/` por SFTP a una carpeta `0700`
**fuera del repositorio y fuera de `versiones/`**, con `MANIFIESTO.json` +
SHA-256. **Prueba de restauración real antes de tocar producción**: si la
restauración no funciona, la copia no es una copia.

## 3 · Transferencia selectiva

1. Diff por SHA-256 entre el backup y el paquete: transferir **solo lo que
   cambia** (más lo nuevo).
2. `put` por SFTP a `/LibraryDS-OuiHeberg/` (código) y `/datos/` (datos, solo
   lo autorizado).
3. **Nuevo y obligatorio en v3.20.2:** subir a la raíz remota
   `bin/node` (respetando el bit de ejecución: `chmod 755` tras el `put`) y
   `freellmapi/` completo. Son ~190 MB: dejalos para el final y comprueba que
   la transferencia no se cortó.
4. Verificar **descargando** y comparando SHA-256, fichero a fichero.

## 4 · Activación y verificación (lo que demuestra que está activa)

> No des por activa la versión porque OuiPanel diga `running`: la versión en
> memoria se demuestra así.

```bash
# 1) versión real en memoria
curl -s https://libraryds.duckdns.org/health        # debe decir 3.20.2
# 2) recurso nuevo servido por el proceso vivo
curl -s -o /dev/null -w '%{http_code}\n' https://libraryds.duckdns.org/escritor.js
curl -s https://libraryds.duckdns.org/ | grep -c '?v=3.20.2'   # >= 13
```

**FreeLLMAPI (lo que no se había podido comprobar nunca):**

```bash
# 3) el router está escuchando y responde
curl -s -m5 http://127.0.0.1:31415/api/ping        # {"status":"ok",...}
# 4) su base de datos es PROPIA (no la de otra instalación)
ls -la /datos/freellmapi/freeapi.db                 # creada en el servidor
# 5) la aplicación habla con él (no con el proceso ajeno)
curl -s https://libraryds.duckdns.org/api/admin/ia/estado   # con sesión admin
```

Si `/api/ping` no responde, el router no ha arrancado: revisar
`/datos/freellmapi/router.out` (no contiene secretos salvo el token, que no se
imprime). **No lances un `node` a mano** sin entender por qué falló el hook.

## 5 · Comprobación funcional (sin coste de IA)

| Comprobación | Esperado |
|---|---|
| `/health` | `{"status":"ok","version":"3.20.2"}` |
| Admin IA sin sesión | **401** |
| Admin IA con rol no admin | **403** |
| `/api/admin/ia/proveedores` | **200** con proveedores y salud real |
| `/api/admin/ia/modelos` | **200** con catálogo, capacidades y límites |
| `PATCH /api/admin/ia/modelos/<id>` | activa/desactiva de verdad |
| `POST /api/admin/ia/modelos/<id>/probar` | honesto: `ok:false` si no hay clave |
| `POST /api/admin/ia/control` con `asignar` | guarda y **aplica** en `/consultar` |
| Escritor → IA | usa el modelo asignado a esa función |
| Consola del navegador | 0 errores en Gestión de IA |

**No ejecutar** `probar_chat` ni «probar todos» contra proveedores de pago sin
autorización (D-013). Los caminos de error SÍ están probados con clave inválida.

## 6 · Reversión

```bash
# 1. Devolver los ficheros del backup por SFTP (código + /datos/)
# 2. Verificar por descarga + SHA-256 contra el MANIFIESTO.json del backup
# 3. Reiniciar en OuiPanel (autorización del propietario)
# 4. Comprobar la reversión:
curl -s https://libraryds.duckdns.org/health        # vuelve a la versión anterior
curl -s -o /dev/null -w '%{http_code}\n' https://libraryds.duckdns.org/escritor.js
```

Para que el router **no** reaparezca tras la reversión, retirar también
`bin/` y `freellmapi/` del árbol remoto y `/datos/freellmapi/` (la copia de
seguridad los conserva).

---

## Resumen para el propietario

- Paquete **listo y verificado** (manifiesto 0 discrepancias, binarios Linux).
- Incluye el runtime: **no depende del node del sistema ni de mi Mac**.
- **Falta tu autorización** para transferir (~190 MB) y para el reinicio.
- Todo lo demás está probado en local: 42/42 baterías, 1843 comprobaciones.