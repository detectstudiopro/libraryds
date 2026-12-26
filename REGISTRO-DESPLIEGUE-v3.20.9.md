# REGISTRO DE DESPLIEGUE — LibraryDS v3.20.9

**Fecha:** 18/11/2026 · **Servicio:** OuiHeberg #75382 (`gm59-mrs.ouiheberg.com`)
**Paquete:** `versiones/paquete_v3.20.9_despliegue_20261118_230831/` (1,5 MB)
**Delta sobre:** v3.20.8 · **Encargo:** `CORREO-ADMIN-001`

## 1. Contenido (22 ficheros)

| Fichero | SHA-256 (16) | Bytes |
|---|---|---|
| `version.txt` | `e8cfda78d5f227f4` | 7 |
| `backend/version.txt` | `e8cfda78d5f227f4` | 7 |
| `CHANGELOG.md` | `96062c0a2928f35e` | 80499 |
| `PROGRESO.md` | `dec0f9417995d9e6` | 233975 |
| `COLA-TRABAJO.md` | `505bb5e44284a4e3` | 30395 |
| `backend/correo_envio.py` | `3cae4eda0adfa78f` | 29499 |
| `backend/app.py` | `c7616d9651601bda` | 314867 |
| `backend/pruebas_correo_envio.py` | `f7312e9f85590d05` | 16736 |
| `backend/pruebas_novedades.py` | `d9c8a7f2dec03d60` | 31061 |
| `frontend/script.js` | `55e992ae7cc57779` | 298127 |
| `frontend/index.html` | `202c1172b6ee37e1` | 87685 |
| `frontend/style.css` | `2795f775cb566ebe` | 121342 |
| `frontend/idiomas/es.json` | `bca2ad435fac6a92` | 76915 |
| `frontend/idiomas/ca.json` | `7ad7389072326b84` | 76254 |
| `frontend/idiomas/en.json` | `e96b1c0e82407498` | 72873 |
| `pruebas_frontend/correo_admin.js` | `8d6b2ec8f9b1c3a5` | 17580 |
| `pruebas_frontend/novedades_admin.js` | `38b2c74b873478bd` | 14722 |
| `cola.json` | `cea8de1bbed95314` | 34063 |
| `COLA-TRABAJO-ESPECIFICACIONES/correo-admin.md` | `dd626b85d7be74b2` | 10279 |
| `REGISTRO-DESPLIEGUE-v3.20.8.md` | `2e77384c91bc1142` | 4681 |

*(hashes completos y hash global en `HASH-GLOBAL.txt` del paquete)*

## 2. Qué se arregla / qué se estrena

- **Nuevo:** envío de correos a los usuarios desde Administración, con tres
  plantillas (Novedades · Errores o caídas · Reinicios programados) y asunto
  libre, en **CCO**, con logo por URL pública y **baja reversible**.
- **Servidor nuevo:** `backend/correo_envio.py`. En él viven ahora
  `_smtp_config()` y `_enviar_correo()`, **trasladados desde `app.py` sin
  cambiar su comportamiento** (la recuperación de contraseña y los avisos de
  cuenta siguen igual).
- **Frontal:** bloque en el panel + cuadro flotante `#correo-aviso`, 39 claves
  i18n nuevas en es/ca/en.
- **Cambio de comportamiento a vigilar:** el envío sale **un mensaje por
  destinatario** (antes no existía). Quien esté de baja se omite y se cuenta.

## 3. Pruebas antes de subir

- `backend/pruebas_correo_envio.py` **87/87** (nueva).
- `pruebas_frontend/correo_admin.js` **0 fallos** (nueva).
- Sin regresión: `pruebas_novedades.py` 121/121 · `pruebas_auth_oauth.py`
  196/0 · `pruebas_i18n_backend.py` 6/0 · `pruebas_i18n.py` 70/0 ·
  `pruebas_traduccion.py` 131/0 · `pruebas_servicios_externos.py` 41/0.
- **Verificación con correo real** en local aislado con servidor SMTP de
  captura: remitente «LibraryDS <detect.studio.pro@gmail.com>», `To` en el
  remitente y dirección en CCO, logo por URL, nombre resuelto desde la cuenta,
  página pública de baja, exclusión automática y reactivación.

## 4. Tras el reinicio (rellenar)

- `/health` → **3.20.9** (una sola comprobación).
- Administración → «Redactar correo»: abre el cuadro y enseña «Correo
  configurado ✓».
- Envío de prueba real **a la cuenta del propietario** (novedades, ca y en):
  comprobar que llega con el logo, el nombre y el enlace de baja.
- Pulsar el enlace de baja y confirmar que el siguiente envío omite a esa
  cuenta y lo dice; reactivarla desde el cuadro y volver a enviar.
- Comprobar que la recuperación de contraseña sigue funcionando (usa el mismo
  `_enviar_correo`, ahora en el módulo nuevo).
- `/datos/`, usuarios y claves: intactos.
</content>