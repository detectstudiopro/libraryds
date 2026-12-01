# Informe de recuperación de LibraryDS en producción

**Fecha:** 7 de noviembre de 2026, ~11:07 h
**Autorizado por:** el usuario (recuperación expresa de producción)

---

## 1. Causa demostrada de la caída

El add-on `local_libraryds` quedó en estado `error` porque **el kernel mató su
proceso por agotamiento de memoria (OOM)**.

Evidencias (no hipótesis):

- `/supervisor/addons/local_libraryds/info` → `state: error`.
- Registro del add-on: arranca (`legacy-services successfully started`) y acto
  seguido aparece **`Killed`** — firma clásica del OOM killer.
- `dmesg`: **7 eventos OOM** en el sistema. Los dos últimos:
  - `Killed process … (tesseract) … anon-rss:199776kB` (~195 MB)
  - `Killed process … (python3) … anon-rss:146756kB` (~143 MB)
- Memoria del sistema en el momento del fallo: **1 841 MB totales, ~1 400 MB
  usados, 17 MB libres y swap al 94 %** (960 MB de 1 024 MB).

**Detalle importante hallado:** uno de los procesos matados fue **`tesseract`**.
Eso viene de la versión desplegada entonces en producción (v3.0.3, que aún
conservaba el OCR del servidor para imágenes): una petición de OCR sobre una
imagen disparaba tesseract dentro del contenedor y el kernel lo mataba. La
versión local v3.0.4 ya elimina ese camino (el OCR se hace en el navegador),
pero **producción seguía con el código anterior**.

El factor de fondo es estructural: Raspberry Pi 4 de **2 GB** con 10 complementos
(Studio Code Server, Matter Server,AirCast…), que es exactamente el problema que
estudiamos para el traslado a un VPS.

---

## 2. Estado inicial y final

| | Antes | Después |
|---|---|---|
| `local_libraryds` | **error** (proceso muerto) | **started** |
| `/health` público | no respondía | `{"status":"ok","version":"3.0.3"}` HTTP 200 |
| `local_mds` (SkateDS) | started 9.9.17 | **started 9.9.17 — sin tocar** |
| Eventos OOM | 7 | **7 — ninguno nuevo** |
| Usuarios / sesiones / uploads | intactos | **intactos, verificados** |

---

## 3. Versión de producción

- **Código en ejecución: v3.0.3** (`/share/libraryds/app`).
- Metadatos del add-on en Home Assistant: `2.7.0` (etiqueta del `config.yaml`,
  desactualizada respecto al código). No se ha cambiado: no era necesario para
  recuperar y habría implicado reconstruir el add-on.

---

## 4. Archivos y configuraciones modificados

**Ninguno.** La recuperación se hizo **reiniciando el add-on** vía la API del
Supervisor (`POST /addons/local_libraryds/restart`). No se editó código, ni
configuración, ni datos. La única escritura nueva es el backup que se creó
antes de intervenir.

---

## 5. Backups realizados y cómo restaurarlos

**Backup previo verificado:**

```
/share/libraryds/backups/pre_recuperacion_20261107_105946/
├── app_v270/      (código desplegado, 75,6 MB)
├── usuarios.json  sesiones.json  config_ia.json  free_prueba.json
└── SHA256SUMS     (167 ficheros · 167/167 hashes correctos)
```

Restaurar (por ejemplo los datos, si alguna vez se corrompieran):

```bash
B=/share/libraryds/backups/pre_recuperacion_20261107_105946
cp -a $B/usuarios.json $B/sesiones.json $B/config_ia.json $B/free_prueba.json /share/libraryds/
```

Restaurar el código:

```bash
B=/share/libraryds/backups/pre_recuperacion_20261107_105946
cp -a $B/app_v270/. /share/libraryds/app/
# y reiniciar el add-on desde Home Assistant
```

---

## 6. Acciones de recuperación ejecutadas

1. Diagnóstico en modo lectura (estado, logs, OOM, memoria, datos).
2. **Backup completo y verificado** antes de tocar nada.
3. Intento de liberar caché (`drop_caches`): **no permitido**, Home Assistant OS
   monta `/proc/sys` en solo lectura. No insistí: no era necesario.
4. **Reinicio del add-on** con la API del Supervisor (acción mínima y
   reversible).
5. Verificación pública y funcional.

---

## 7. Pruebas realizadas y resultados

| Comprobación | Resultado |
|---|---|
| Estado del add-on | ✅ `started` |
| `/health` público (HTTPS) | ✅ HTTP 200 · v3.0.3 |
| Carga de la interfaz en navegador | ✅ login visible, título correcto, recursos servidos |
| Motor OCR presente en producción | ✅ `window.ldsOCR` cargado (v3.0.3 lo incluye) |
| Acceso Free / sesión de invitado | ✅ entra, badge «Acceso Free · Invitado» |
| Navegación por paneles (Documento, Corrección, Traducciones, Consultas) | ✅ 4/4 |
| Usuarios y datos persistentes | ✅ tamaños idénticos, 805 ficheros en `uploads` |
| Eventos OOM nuevos | ✅ **ninguno** tras el arranque |
| SkateDS | ✅ `started` y respondiendo por su URL pública |
| Home Assistant | ✅ operativo (Supervisor y add-ons responden) |

**No se han creado, modificado ni eliminado documentos reales.** No se ejecutó
ningún análisis pesado para no castigar la memoria.

---

## 8. Consumo de memoria observado

| Momento | Usada | Disponible |
|---|---|---|
| Antes de recuperar (caído) | ~1 371 MB | ~443 MB |
| Tras arrancar LibraryDS | ~1 400 MB | ~414 MB |

→ **LibraryDS consume aprox. 500 MB en reposo** sobre un total de 1 841 MB, con
el sistema ya al 76 % de su RAM. **No hay margen estructural**: cualquier pico
(OCR, análisis largo, conversión de PDF) puede volver a provocar la caída.

---

## 9. Riesgos que siguen pendientes

1. **Recaída probable.** La causa raíz (2 GB de RAM compartidos con 10 add-ons)
   no se ha resuelto; solo se ha recuperado el proceso. Un pico de memoria
   volverá a tumbar el add-on.
2. **El add-on no tiene watchdog activo**: si cae, Home Assistant **no** lo
   reinicia solo. Hay que repetir el reinicio manual.
3. **Los metadatos del add-on dicen 2.7.0** mientras el código es 3.0.3: en un
   futuro despliegue conviene sincronizarlos.
4. **v3.0.3 conserva el OCR del servidor** para imágenes (el que mató
   `tesseract`). La versión local v3.0.4 lo eliminó; desplegarla reduciría mucho
   el riesgo, pero requiere tu autorización.
5. **Swap al 94 %** sobre un pendrive USB: rendimiento degradado y desgaste del
   medio.

---

## 10. Procedimiento exacto para revertir los cambios

**No hay nada que revertir:** no se modificó código, configuración ni datos. Si
en el futuro quieres dejar el sistema exactamente como estaba hoy tras la
recuperación, basta con:

- No hacer nada (el add-on está `started`).
- Si se desea pararlo: Home Assistant → Ajustes → Complementos → LibraryDS →
  Detener. (No es recomendable: dejaría el servicio caído.)

Y si algún cambio futuro estropeara la instalación, los backups anteriores
siguen intactos en `/share/libraryds/backups/`:

- `pre_recuperacion_20261107_105946` (de hoy, verificado)
- `pre_despliegue_v300_20261107_011257` (anterior a desplegar v3.0.3)
- `pre_i18n_generada_20261106_205021`, `pre_correccion_20261106_230954`, etc.

---

## 11. Siguiente paso recomendado

La recuperación es **temporal**. Con lo medido hoy (500 MB de LibraryDS sobre
una Pi con 2 GB y swap al 94 %), la solución estable es el traslado a un VPS de
4 GB (informe de alojamiento: OVHcloud VPS-1, 4,61 €/mes IVA incluido), con la
Pi intacta como respaldo. Eso lo hacemos cuando decidas.
