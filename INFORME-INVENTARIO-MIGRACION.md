# Inventario técnico y plan de migración — SkateDS, LibraryDS, PadelDS

**Fecha:** 7 noviembre 2026 · **Fase:** solo inspección (nada modificado, nada contratado)
**Presupuesto:** 5–8 €/mes IVA incluido, también en renovación.

---

## 1. Inventario real

| | **SkateDS** | **LibraryDS** | **PadelDS** |
|---|---|---|---|
| Repositorio | `~/MusicDetectStudio` | `/Users/albertruiz/LibraryDS` | `~/PadelDS` |
| Tamaño en disco (Mac) | 2,2 GB | 2,6 GB | 153 MB |
| **Código vivo a migrar** | **~262 MB** (app 187,5 + bin 74,7) | **~76 MB** | **~45 MB** |
| Tamaño en producción | 262 MB | 76 MB | **no está en producción** |
| Datos persistentes | ~100 KB (JSON: usuarios, claves Pro, estado IA/descubrimiento, TLS) | ~1,2 MB (5 usuarios, sesiones; **805 ficheros de 20 KB que son basura de pruebas automáticas**) | **0** — todo en `localStorage` del navegador |
| Lenguaje / servidor | Python (http.server estándar) | Python + Flask | JavaScript + three.js |
| Versión | 15.1.1 | 3.0.4 local / **3.0.3 en producción** | 0.6.1 |
| Puerto | 8642 | 5002 | 8585 (solo desarrollo) |
| Dependencias | **ffmpeg** (vía `imageio-ffmpeg`), **yt-dlp**, **rclone** (binario propio en `bin/`), numpy, opencv | Flask, pypdf, flask-cors, python-docx, pyspellchecker, Pillow, cryptography | `three` (única dependencia npm) |
| Binarios nativos | sí (rclone 74,7 MB) | no | no |
| RAM observada | no medida (contenedor aislado) | **~500 MB en reposo** (medido hoy en la Pi) | n/a |
| Proceso persistente | add-on HA `local_mds` (s6) | add-on HA `local_libraryds` (s6) | ninguno |
| Dependencia de Home Assistant | **ninguna** (verificado) | **ninguna** (verificado) | ninguna |

### Hallazgos que cambian el panorama

1. **Los 3 proyectos son portables**: ninguno referencia `hassio`, `supervisor` ni rutas de `/share` en su código. SkateDS usa `MDS_DATOS` y LibraryDS `LDS_DATOS` (variables de entorno) para sus datos.
2. **LibraryDS SÍ guarda el original del usuario** en `uploads/` (para poder descargarlo). En producción solo hay **basura de pruebas automatizada**, ningún documento real: 805 ficheros · 20 KB. Conviene limpiarlos al migrar.
3. **PadelDS no necesita servidor**: es una SPA (index.html + three.js) con los datos en el navegador. Necesita **hosting estático**, no Python.
4. **Riesgo de versión de Python**: LibraryDS se desarrolla con **3.14**; producción corre Alpine (3.12/3.13).

---

## 2. Compatibilidad con OuiHeberg

### Python Alpha — 2,99 €/mes IVA incl.
4 vCores · 5 GB RAM · 15 GB SSD · pip/requirements.txt · Proxy Manager con SSL gratuito · CRON · **reinicio automático** · 5 copias externas · anti-DDoS · Git deploy.

| Proyecto | ¿Encaja? | Por qué |
|---|---|---|
| **SkateDS** | ✅ **Sí, con condiciones** | Flask + ffmpeg + yt-dlp + rcompound van por pip; rclone ya lleva su binario. **Condición:** crear `requirements.txt` (hoy no existe en el repo: las dependencias están instaladas a mano en el Mac). 262 MB caben en 15 GB. |
| **LibraryDS** | ✅ **Sí, con condiciones** | `requirements.txt` ya existe. 76 MB en 15 GB sobran. **Condición:** verificar que arranca en **Python 3.13** (OuiHeberg llega a 3.13; local usa 3.14). |
| **PadelDS** | ❌ **No lo necesita** | Es estático. Un Python Alpha para servir HTML es derroche; vale un hosting web. |

**Limitación clave de OuiHeberg, documentada en su web:** *«Cada alojamiento Python ejecuta un solo archivo, es decir, una aplicación. Para alojar varias aplicaciones Python, contrata un plan por aplicación o un VPS Linux con acceso root.»* → **SkateDS y LibraryDS necesitan 2 planes.**

### Recursos anunciados frente a garantizados
Los planes Python publican «4 vCores, 5 GB» como recursos del entorno; OuiHeberg no publica una garantía numérica de CPU/RAM dedicada por plan (sí en sus VPS KVM, donde anuncia «recursos estrictamente reservados»). Para dos apps que usan ~500 MB + picos de ffmpeg, 5 GB por plan es margen suficiente en cualquier caso.

---

## 3. Propuesta conjunta y coste

| Opción | Composición | Mes | Año | ¿Dentro de 5–8 €? |
|---|---|---|---|---|
| **A** | 2 × Python Alpha | **5,98 €** | 71,76 € | ✅ Sí |
| **B** | 2 × Python Alpha + Web Essentiel (PadelDS) | **8,97 €** | 107,64 € | ❌ No |
| **C** | 1 × VPS Linux 04G (4 GB, 2 vCores, 45 GB NVMe, root) | **7,00 €** | 84,00 € | ✅ Sí |

Renovación: OuiHeberg declara **«sin permanencia, el precio mostrado es la tarifa mensual normal, pagas lo mismo al renovar»**. Sin sorpresas.

---

## 4. Recomendación inequívoca

**Si migramos ya las dos aplicaciones que están en producción: opción A — 2 × Python Alpha, 5,98 €/mes IVA incluido.** Caben las dos con holgura (5 GB RAM cada una), reinicio automático incluido (resuelve el problema actual de que el add-on no tiene watchdog), SSL y dominio con Proxy Manager, y no hay que administrar Linux.

**Si además queremos mover PadelDS ahora: opción C — VPS Linux 04G, 7,00 €/mes.** Es la única forma de alojar los tres dentro del presupuesto: un solo servidor con root para Python, Node, ffmpeg y tres servicios. A cambio hay que administrar Linux (systemd, Caddy, cortafuegos, copias propias).

**Mi recomendación práctica: opción A ahora, PadelDS cuando toque** — PadelDS hoy solo corre en local, no hay urgencia ni usuarios esperando. Se añade después (hosting web de 2,99 € o el propio VPS si para entonces ya lo tenemos).

---

## 5. Plan de migración (orden y fases)

**Orden recomendado: 1.º LibraryDS → 2.º SkateDS → 3.º PadelDS.** LibraryDS primero porque es el que está cayéndose y el que menos dependencias nativas tiene; SkateDS después, con más tiempo para validar ffmpeg y audio.

### Por proyecto

**LibraryDS** (medio día)
- Llevar: `app/` completo (código + `idiomas/` + `vendor/` + `manual/`) y los datos `usuarios.json`, `sesiones.json`, `config_ia.json`, `free_prueba.json`, `uploads/`.
- Excluir: `versiones/` (snapshots), `.backups/`, `__pycache__`, y los **805 ficheros de prueba** de `uploads/`.
- Instalar: `requirements.txt` tal cual (Flask, pypdf, python-docx, pyspellchecker, Pillow, cryptography).
- 🔴 **Condición previa:** probar arranque en Python 3.13 (o adaptar el código).
- Probar: login, los 6 paneles, análisis breve, exportación.

**SkateDS** (medio día)
- Llevar: `app/`, `bin/` (rclone), y los JSON de datos/acceso.
- Excluir: `versiones/`, `backups_locales/`, `copias/`, `manual*`, `herramientas/`, `docs/` (1,5 GB de material histórico).
- 🔴 **Condición previa:** crear `requirements.txt` con lo que hoy está instalado a mano (Flask, numpy, opencv-python, imageio-ffmpeg, language-tool_python, yt-dlp) y verificar versiones.
- Probar: subida de audio, separación, descarga, biblioteca.

**PadelDS** (1 hora)
- Llevar: `index.html`, `css/`, `js/`, `src/`, `assets/`, `vendor/` (~45 MB).
- Excluir: `node_modules/`, `copias/`, `test/`, `docs/`.
- No requiere Python ni Node en producción.

### Común a los tres
1. **Backup verificable con SHA-256** antes de tocar nada (la Pi queda intacta como respaldo).
2. Subir por SFTP/Git; datos en rutas propias con variables de entorno.
3. Dominios: `musicds.duckdns.org` y `libraryds.duckdns.org` pueden **conservarse** apuntando al nuevo servidor (acción tuya en DuckDNS). PadelDS usaría un subdominio nuevo.
4. HTTPS: Proxy Manager de OuiHeberg (Python) o Let's Encrypt (VPS).
5. **Prueba de restauración** real de una copia antes de dar nada por bueno.
6. Vuelta atrás: no cambiar el DNS hasta validar; la Pi sigue operativa.

---

## 6. Riesgos y bloqueos reales

1. **Python 3.14 → 3.13 (LibraryDS)**. Es el único bloqueo técnico serio. Se resuelve probando el arranque en 3.13 antes de migrar; si algo falla, se adapta el código o se usa el VPS (donde se instala la versión que haga falta).
2. **SkateDS no tiene `requirements.txt`**: sus dependencias viven instaladas en el Mac. Hay que reconstruirlas y verificarlas.
3. **ffmpeg y rclone** en Python Alpha seinstalan vía pip/binario incluido: funcionan, pero el rendimiento de audio sobre CPU compartido no está medido.
4. **OuiHeberg es un proveedor francés pequeño** (AS208226, 4,7/5 en 793 reseñas). SLA y soporte 24/7 declarados; sin trayectoria larga comparable a OVH o Hetzner.
5. **PadelDS queda sin hogar** si se elige la opción A. Hoy no es problema (no está en producción).

---

## 7. Conclusión

**Sí caben, y con margen, dentro del presupuesto: 5,98 €/mes (opción A) o 7,00 €/mes (opción C, con los tres).** No hay blocker técnico insalvable: los tres proyectos son portables, sin dependencias de Home Assistant, y sus datos reales son diminutos (1,3 MB entre todos). El único punto a verificar antes de contratar es **Python 3.13 para LibraryDS**, y el único trabajo extra es **documentar las dependencias de SkateDS**.

**No he contratado nada, no he modificado ningún proyecto y no he tocado producción.**
