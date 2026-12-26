# Registro de despliegue · LibraryDS v3.20.3

Corrección de tres defectos reales del cuadro de novedades encontrados en
producción con la v3.20.2 ya desplegada. Servicio OuiHeberg #75382.

## 1 · Qué fallaba (tres causas raíz, medidas)

| # | Síntoma | Causa raíz (verificada) |
|---|---|---|
| 1 | El cuadro de novedades no se cerraba ni con la X ni con la cuenta atrás | El JS sí ponía `caja.hidden = true`, pero `.novedades-aviso { display: flex }` anulaba el `display: none` de la hoja del navegador: **cualquier regla `display` del autor gana a la del agente**. El cuadro era visible incluso antes de ejecutar JS. El mismo fallo mantenía abierta la zona de morfología de Traducción (`.trad-calidad { display: flex }`, `#trad-morfologia`). |
| 2 | «Sin novedades» habiendo novedades | `CHANGELOG.md` **no existía en la raíz de producción**: `app.py` lee `../CHANGELOG.md`, al no estar devuelve `""`, `puntos_version` → `[]` y el frontal imprime «sin novedades». Estaba en el árbol de pruebas y en el paquete, pero nunca se transfirió. |
| 3 | Las viñetas salían cortadas y con markdown | El lector cogía solo la **primera línea** de cada viñeta; el CHANGELOG escribe cada punto en varias líneas con las siguientes sangradas: se perdían 445 líneas de continuación. Además dejaba `**` y backticks visibles. |

Cuarto hallazgo del mismo módulo (corregido): `historial()` promete «de más nueva
a más antigua» y devolvía el orden del fichero, que empieza por v3.15.3.

## 2 · Correcciones

- **CSS** (`frontend/style.css`): regla global `[hidden] { display: none !important }`
  con su explicación. Verificado antes de aplicarla: ninguna regla del autor
  muestra un elemento con `hidden`, y el JS solo usa la propiedad `.hidden`
  (que añade o quita el atributo), así que la regla no estorba nada.
  arregla `#trad-morfologia`.
- **`CHANGELOG.md`**: se sube a la raíz del servicio (falta real de producción).
- **Lector** (`backend/novedades.py`): función compartida `_puntos_bloque()` que
  une las líneas de continuación sangradas, limpia el markdown de énfasis
  (`**`, backticks y cursivas) y respalda en los párrafos `**…**` cuando el
  bloque no tiene viñetas (v3.20.1, que el lector anterior cogía de casualidad).
  `historial()` ordena por número de versión descendente (estable).
- **Versión**: `3.20.2` → `3.20.3`, con su sección en el CHANGELOG. Necesario
  además porque `novedades_vistas.json` de producción tenía registrada la
  3.20.2 (el usuario cerró el cuadro sin poder leerlo): con la versión nueva el
  aviso se muestra una vez y se comprueba de verdad que funciona.

## 3 · Ficheros transferidos y verificación

Una sola sesión SFTP, comando por stdin con la contraseña del Llavero. Subidos
desde el paquete verificado
`versiones/paquete_v3.20.3_despliegue_20261117_065313/` (908 ficheros,
MANIFIESTO 908/908, hash global `6e9c056b5fa6ae4743c88d55515bc617d41afa8a25d518ef05cb56458b92bd56`):

| Fichero remoto | SHA-256 (local = remoto) | Bytes |
|---|---|---|
| `/LibraryDS-OuiHeberg/version.txt` | `534cb244d6bbe7974c2a815740c7d26fee82411ee00cf37a2fac5e3968092d71` | 6 |
| `/LibraryDS-OuiHeberg/CHANGELOG.md` | `909cdf1694de098f7a1f75e222123d80f533270b66c4dd4d506c18c0e091324d` | 70141 |
| `/LibraryDS-OuiHeberg/frontend/style.css` | `892cddf2f40199420278a1e25f0e2d38e2d823e37927a265c32647ecab7b56d2` | 110632 |
| `/LibraryDS-OuiHeberg/backend/novedades.py` | `7c78bdb71a04bdbf548a8d843452dfd61149e657091d06d1ac26ad309b97313c` | 7605 |

Verificación **por descarga + SHA-256: 4/4 idénticos**. Sin staging: `put`
directo (el `rename` no cruza directorios en ese host).

No se tocó `/datos/`, `usuarios`, `sesiones`, `secrets/`, `uploads/`, los `.md`
existentes del servicio ni `requirements.txt`. No se suben ficheros de pruebas:
producción no los tiene (comprobado con `ls -la` de `backend/`).

## 4 · Estado en vivo (verificado tras el reinicio)

- `/health` → `{"status":"ok","version":"3.20.3"}`. El reinicio se confirma por
  el arranque nuevo del router en `/datos/freellmapi/router.out` (catálogo
  v2026.11.17 aplicado: 547 modelos actualizados) y porque `flm_arranque` lo
  relanzó desde el proceso nuevo.
- Router: **sin nuevos errores de `ENCRYPTION_KEY`** (los 794 del registro son
  todos anteriores al despliegue de v3.20.2). `puerto-real.txt` = **31416**: al
  reiniciar, 31415 todavía estaba ocupado y `listenWithScan` subió de puerto; el
  lanzador apuntó `config_ia.json` al puerto real, como está diseñado.
  **Observación:** en el registro se ven dos arranques seguidos (31415 y 31416):
  si en OuiPanel hay dos procesos `node`, el de 31415 es el anterior y puede
  detenerse; no afecta a la aplicación, que usa el puerto real registrado.
- `style.css` servido con la regla `[hidden]` (línea 3111, 110632 B) y
  `/` con `?v=3.20.3` (14 referencias); públicas 200, privadas 401.
- **Cierre comprobado en navegador real** (sesión del propietario): con
  `element.hidden = false` el cuadro se ve (`display: flex`, con tamaño) y con
  `hidden = true` desaparece (`display: none`, sin tamaño). El **recorrido real
  también ocurrió**: el cuadro se mostró solo al entrar (3.20.3 sin vista) y la
  cuenta atrás lo cerró ella sola (`display: none`), registrando el visto.
- **Contenido comprobado contra la API real**: `/api/novedades` devuelve **8
  puntos** con frases completas (la más larga, 790 caracteres) y sin `**` ni
  backticks. `/api/novedades/historial` → 6 entradas **de más nueva a más
  antigua** (`3.20.2, 3.20.1, 3.20.0, 3.19.0, 3.18.2, 3.18.1`) con 5–8 puntos
  cada una.
- Limitación menor, no tocada: las fechas del historial salen vacías cuando la
  cabecera del CHANGELOG usa el formato `16 Nov 2026` (el lector solo reconoce
  `dd/mm/aaaa`). No es ninguno de los tres defectos corregidos; cambiarlo
  obligaría a otro reinicio.

## 5 · Pruebas

- `pruebas_novedades.py`: **40/40** (sección 6 nueva: frases completas de más de
  60 caracteres, sin markdown residual, v3.20.1 conservada, regla `[hidden]`
  presente, `.novedades-aviso` intacto, historial de nueva a vieja).
- Backend: 38 baterías en verde sobre 42. Las 4 restantes son fallos
  **preexistentes y ajenos**: `pruebas_literario` y `pruebas_cierre_correccion`
  necesitan fixtures de `/tmp` perdidas (documentado como NO EJECUTABLE en
  `ESCRITOR-SEGUIMIENTO.md`), `pruebas_ocr_backend` pasa 18/18 ejecutada desde la
  raíz del repo, y `pruebas_consolidacion` pasa 70/70 (su único fallo es de
  tiempo: 21,9 s frente a un límite de 15 s).
- Frontal jsdom: **9/9**. `dom_traduccion` se comparó con y sin la regla
  `[hidden]` contra servidor local y contra el paquete previo: resultado
  idéntico (su fallo es preexistente y errático, no regresión).

## 6 · Reversión

1. Copia local de los cuatro ficheros anteriores en `/tmp/lds_verif/`.
2. Backup completo del servicio en OuiHeberg ya existente (UUID
   `97be78e6-7ff0-4244-b432-ee8fff97dc9d`).
3. Reversión = `put` de los ficheros anteriores por SFTP, verificar por
   descarga + SHA-256, reiniciar en OuiPanel. Los datos no se tocan.

## 7 · Estado final

**COMPLETADO Y VERIFICADO EN PRODUCCIÓN** (17/11/2026, tras el reinicio del
propietario):

| Comprobación | Resultado |
|---|---|
| `/health` | `3.20.3` |
| Cierre del cuadro | `hidden=false` → `flex` y visible; `hidden=true` → `none`; la cuenta atrás lo cerró sola |
| Novedades de la versión | 8 puntos, frases completas, sin markdown residual |
| Historial | 6 entradas, de más nueva a más antigua, con puntos completos |
| Router FreeLLMAPI | arrancado, catálogo 2026.11.17 aplicado, sin errores nuevos de `ENCRYPTION_KEY` |
| Rutas públicas / privadas | 200 / 401 |
| Datos | `/datos/` intacto; solo `novedades_vistas.json` cambió (registró `3.20.3`), que es lo que hace la aplicación al cerrar el cuadro |

Pendiente menor (opcional, no bloquea): si hubiera dos procesos `node` en el
panel, el del puerto 31415 es del arranque anterior y puede detenerse.
```