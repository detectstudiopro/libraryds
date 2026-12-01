# REGISTRO-DESPLIEGUE-v3.15.1.md — Traducción (motor propio, clásicas e idiomática)

**Estado: v3.15.1 DESPLEGADA Y VALIDADA EN PRODUCCIÓN** el 12/11/2026
(`https://libraryds.duckdns.org/health` → `{"status":"ok","version":"3.15.1"}`).

- **Paquete desplegado:** `versiones/paquete_v3.15.1_20261112_021507/`
  (24 ficheros + `MANIFIESTO.json` con SHA-256, motores y pruebas documentados).
- **Respaldo recuperable de v3.14.1:**
  `versiones/copia_produccion_v3.14.1_antes_v3.15.1_20261112_063244/`
  (10 ficheros descargados de producción; 7/7 con SHA-256 idéntico al paquete
  v3.14.1 desplegado; los 3 ficheros nuevos se marcaron como ausentes).
- **Rollback:** restaurar ese respaldo (o el paquete v3.14.1
  `versiones/paquete_v3.14.1_20261111_184334/`) y reiniciar por OuiPanel →
  `/health` → `3.14.1`.

---

## 1. Preparación (antes de tocar producción)

| Comprobación | Resultado |
|---|---|
| Producción en v3.14.1 | ✔ `/health` → `3.14.0`→`3.14.1` |
| Paquete íntegro (24 ficheros + SHA-256) | ✔ |
| Paquete == versión probada | ✔ 17/17 ficheros de código idénticos al repositorio probado (90 + 20 + 720 pruebas) |
| Respaldo recuperable creado | ✔ 10 ficheros; 7/7 coincidentes con v3.14.1 |
| Rollback disponible | ✔ paquete v3.14.1 íntegro |
| Protegidos y datos anotados | ✔ `auth.js` 76 633 B (9 nov), `i18n.js` 15 790 B (7 nov), `/datos/` (usuarios 690 B, secretos 0600) |

## 2. Transferencia y verificación

- **14 ficheros** transferidos por SFTP (uno por sesión, tamaño verificado en
  sesión), todos al primer intento:
  `backend/{app.py, traductor.py, motor_clasicos.py, motor_argos.py, i18n.py,
  version.txt}`, `version.txt`, `requirements.txt`,
  `frontend/idiomas/{es,ca,en}.json`, `frontend/{script.js, index.html,
  style.css}`.
  (Las pruebas y la documentación quedan en el repositorio/paquete, igual que en
  despliegues anteriores: no las sirve el frontal.)
- **Verificación por descarga + SHA-256: 14/14 idénticos** al MANIFIESTO.
- **Sin daños colaterales:** la raíz del SFTP quedó limpia (comprobado), los
  protegidos y `/datos/` intactos tras la transferencia.
- **Reinicio:** pulsado por el propietario en OuiPanel.

## 3. Validación real en producción

| Comprobación | Resultado |
|---|---|
| `/health` | ✔ `{"status":"ok","version":"3.15.1"}` |
| Frontal servido | ✔ HTTP 200; `script.js` remoto byte a byte igual al del paquete (`6e51d36770bb09a1…`) |
| Código nuevo vivo | ✔ `/traducir` responde con `estado`/`huella`/`edad_s` (solo existen en v3.15.1) |
| Endpoint nuevo `/traducir/motores` | ✔ informa motores; Argos y clásicos se declaran **no disponibles** con el motivo exacto |
| Rutas protegidas sin sesión | ✔ 401 en `/traducir`, `/traducir/motores` |
| Sesión de invitado | ✔ 200 |
| Traducción real (clave del servicio) | ✔ `en_proceso` → **completado en ~50 s**: «The lighthouse was turning on the cliff and Marina climbed the stairs with the lantern…» (motor LLM, proveedor NVIDIA Step 5, sin avisos de integridad) |
| **Idiomática real** | ✔ «¡Choca los cinco!» → **High five!** con los 11 datos (registro coloquial, confianza segura, por qué no literal, alternativas) |
| **Árabe real (RTL)** | ✔ 48 caracteres árabes: «كانت المكتبة صامتة ولم يشعل أحد الضوء…», sin avisos |
| `auth.js`, `i18n.js`, `/datos/`, secretos | ✔ intactos |

## 4. Motores en producción (estado honesto)

- **Motor contextual (NVIDIA Step 5):** operativo, motor principal.
- **Argos (propio local):** **no operativo** en el hosting —`argostranslate` no
  está instalado y sus paquetes requieren `stanza`→`torch` (GBs). El endpoint lo
  declara («No module named 'argostranslate'»), no se simula.
- **MyMemory:** reserva externa con cuota, declarada como tal.
- **Clásicos (evidencia morfológica):** `betacode` no está instalado todavía en
  el entorno Python del servicio (se añadió a `requirements.txt`; la instalación
  efectiva ocurre al reconstruir el entorno, no en cada reinicio). Hasta entonces
  la traducción de latín/griego usa el motor contextual **sin** esa evidencia y
  la interfaz lo indica; `open_words` (64 MB) sigue siendo un recurso opcional en
  `/datos/recursos/`. Es la degradación prevista y documentada.

## 5. Incidencias

- Ninguna que impidiera el despliegue. La validación con proveedor real se hizo
  con tres llamadas mínimas (texto largo, idioma, árabe).
