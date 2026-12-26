# DESPLIEGUE-v3.15.2.md — Procedimiento exacto (OuiHeberg #75382)

**Estado:** v3.15.2 preparada y verificada en local. **NO DESPLEGADA.** Producción
en v3.15.1. Este documento cuadra exactamente: respaldo, ficheros a transferir,
contenido del paquete y rollback.

---

## 1. Cuadre exacto de ficheros

### 1.1 Lo que cambia v3.15.2 respecto a v3.15.1 (desplegada)

**Modificados (8 ficheros de código/en configuración):**

| Fichero | SHA-256 (16) v3.15.1 → v3.15.2 |
|---|---|
| `backend/traductor.py` | `dc36112a2cd76181` → `6e51d36770bb09a1`… (orden de motores + `MYMEMORY_CONTACT_EMAIL`) |
| `backend/motor_clasicos.py` | `a715c024f1ee4d88` → betacode con respaldo vendorizado |
| `backend/motor_argos.py` | `d58d4aead27048e3` → ctranslate2+sentencepiece (sin stanza) |
| `backend/version.txt` | → `3.15.2` |
| `version.txt` | → `3.15.2` |
| `requirements.txt` | + `ctranslate2`, `sentencepiece` |
| `backend/pruebas_traduccion.py` | 109 → 131 comprobaciones (prueba, no se despliega) |
| `documentacion/*` | documentación (no se despliega) |

**Nuevos (6 ficheros, todos en un directorio):**
`backend/terceros/betacode/{__init__.py, _cli.py, _map.py, _version, conv.py, py.typed}`

**NO cambian (no se transfieren):** `backend/app.py`, `backend/i18n.py`,
`frontend/script.js`, `frontend/index.html`, `frontend/style.css`,
`frontend/idiomas/{es,ca,en}.json`. Verificado por SHA-256: son idénticos a los
que ya están en producción.

### 1.2 CONJUNTO EXACTO A TRANSFERIR (14 ficheros)

```
backend/traductor.py
backend/motor_clasicos.py
backend/motor_argos.py
backend/version.txt
version.txt
requirements.txt
backend/terceros/betacode/__init__.py
backend/terceros/betacode/_cli.py
backend/terceros/betacode/_map.py
backend/terceros/betacode/_version
backend/terceros/betacode/conv.py
backend/terceros/betacode/py.typed
```

Del paquete `versiones/paquete_v3.15.2_20261112_091406/` (24 ficheros +
MANIFIESTO.json). **No se transfieren** los 12 restantes: la batería de pruebas y
los 11 ficheros de `documentacion/` (no los sirve el frontal).

### 1.3 Respaldo previo (en el servidor, por SFTP)
Descargar **los 14 ficheros que existan** de la lista 1.2 más `backend/app.py` e
`backend/i18n.py` como referencia de integridad (16 descargas; `terceros/` no
existe en v3.15.1). Verificar contra el MANIFIESTO del paquete v3.15.1.

---

## 2. Pasos de despliegue

1. **Prechecks**: `/health` → `3.15.1`; `auth.js` 76 633 B (9 nov); `i18n.js`
   15 790 B (7 nov); `/datos/` (usuarios 690 B, `secrets/` 0700, clave 0600).
   `MYMEMORY_CONTACT_EMAIL` **ya configurada: no tocar**.
2. **Respaldo** (§1.3) en `versiones/copia_produccion_v3.15.1_antes_v3.15.2_<ts>/`.
3. **Transferencia** de los 14 ficheros de §1.2, uno por sesión SFTP, verificando
   el tamaño en sesión (rutas absolutas: el SFTP trabaja en `/`).
4. **Verificación por descarga**: SHA-256 remoto == MANIFIESTO.json del paquete
   v3.15.2, 14/14.
5. **Comprobación de no daños**: `auth.js`, `i18n.js`, `/datos/` intactos; raíz
   del SFTP sin ficheros sueltos.
6. **Reinicio** por OuiPanel (pulsación del propietario).
7. **Verificación final**: `/health` → `3.15.2`; `/traducir/motores` operativo;
   traducción real de un texto corto; rutas protegidas 401 sin sesión.

## 3. Rollback inmediato a v3.15.1

Fuente autoritativa: `versiones/rollback_v3.15.1_desde_v3.15.2_20261112_093016/`
— **17 ficheros con SHA-256 tomados del paquete DESPLEGADO y verificado en
producción** (no de una copia de desarrollo).

1. Restaurar los 17 ficheros sobre `/LibraryDS-OuiHeberg/` (SFTP, uno por
   sesión, verificando SHA-256 tras descarga).
2. **Eliminar** `backend/terceros/` (no existe en v3.15.1).
3. Reiniciar por OuiPanel → `/health` debe dar `3.15.1`.

No se tocan datos, usuarios, sesiones ni secretos en ningún paso.

## 4. Discrepancias resueltas en esta revisión

- El manifiesto se llama **`MANIFIESTO.json`** (confirmado; el aviso del informe
  anterior era una errata).
- El procedimiento anterior citaba «7 ficheros de código»: el conjunto real es
  **14 ficheros** (§1.2) porque incluye los 6 de `terceros/betacode/`; y
  `app.py`/`i18n.py` **no** se transfieren (no cambian).
- El respaldo `pre_v3152_20261112_080941` es un estado de desarrollo intermedio
  (se tomó tras el primer cambio de MyMemory), por lo que **no** sirve para
  rollback: el rollback autoritativo es el de §3.
