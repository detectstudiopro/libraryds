# REGISTRO DE DESPLIEGUE — LibraryDS v3.20.10

**Fecha:** 19/11/2026 · **Servicio:** OuiHeberg #75382 (`gm59-mrs.ouiheberg.com`)
**Paquete:** `versiones/paquete_v3.20.10_despliegue_20261119_010601/` (1,5 MB)
**Delta sobre:** v3.20.9 · **Origen:** verificación real del propietario

## 1. Contenido (17 ficheros)

| Fichero | SHA-256 (16) | Bytes |
|---|---|---|
| `version.txt` | `bf4e4df148b791a0` | 8 |
| `backend/version.txt` | `bf4e4df148b791a0` | 8 |
| `CHANGELOG.md` | `24e3a20e02e75283` | 82226 |
| `PROGRESO.md` | `82a2c40805dfbccd` | 235644 |
| `backend/correo_envio.py` | `93c4b4fb060ee73a` | 29711 |
| `backend/app.py` | `ed98ab709ce8c348` | 315979 |
| `backend/pruebas_correo_envio.py` | `f246387678f22861` | 16992 |
| `frontend/script.js` | `3ca341a961935c2c` | 298586 |
| `frontend/style.css` | `564aa73e27999b4c` | 121757 |
| `frontend/index.html` | `202c1172b6ee37e1` | 87685 |
| `frontend/idiomas/es.json` | `bca2ad435fac6a92` | 76915 |
| `frontend/idiomas/ca.json` | `7ad7389072326b84` | 76254 |
| `frontend/idiomas/en.json` | `e96b1c0e82407498` | 72873 |
| `pruebas_frontend/correo_admin.js` | `948ed6751136c59b` | 19069 |
| `pruebas_frontend/novedades_admin.js` | `38b2c74b873478bd` | 14722 |
| `cola.json` | `9f08ff9f79441fe1` | 36053 |
| `REGISTRO-DESPLIEGUE-v3.20.9.md` | `7981ac7ca5888e5e` | 3667 |

*(hashes completos y hash global en `HASH-GLOBAL.txt` del paquete)*

## 2. Los tres arreglos y cómo se comprobaron

1. **La cabecera del panel desbordaba.** Medido en el navegador con el panel de
   producción: a 660 px el botón quedaba a 68 px del borde, pero con el panel
   estrecho se salía y se pegaba al ×. Ahora el título se acorta con puntos
   suspensivos (`min-width: 0` + `text-overflow: ellipsis`) y el botón no se
   envuelve: cabecera constante de **45 px** y botón a **68 px** del borde con
   paneles de **660, 420 y 360 px**.
2. **La página de baja ya cumple su promesa.** Lleva el enlace **«Volver a
   activar los avisos»**. Ciclo probado en la instancia local con SMTP de
   captura: envío → página de baja (ca) → «Tornar a activar els avisos» → el
   usuario sale de la lista; reactivación desde la página o desde el panel.
3. **El cuadro se abre en el idioma activo** (`window.i18n.idioma()`), con la
   plantilla en ese idioma.

## 3. Pruebas antes de subir

- `backend/pruebas_correo_envio.py` **88/88**.
- `pruebas_frontend/correo_admin.js` **0 fallos** (incluye: cuadro en catalán
  cuando la interfaz está en catalán; cabecera sin envolver).
- `backend/pruebas_novedades.py` 121/121 · `backend/pruebas_auth_oauth.py`
  196/0 · `backend/pruebas_i18n_backend.py` 6/0.
- Nota honesta: en una pasada apareció `7.3 · con 3 peticiones simultáneas…`
  ([400, 200, 200]) en `pruebas_auth_oauth.py`; es una carrera de hilos de la
  propia prueba, ajena a estos cambios (tres pasadas seguidas: 196/0).

## 4. Tras el reinicio (rellenar)

- `/health` → **3.20.10** (una sola comprobación).
- Administración: el botón de la cabecera no se sale con la ventana estrecha.
- Abrir el cuadro con la interfaz en catalán → asunto y cuerpo en catalán.
- Prueba acordada con el propietario: **pulsar el enlace de baja** y comprobar
  que el siguiente envío lo omite; **reactivarlo desde el panel** y comprobar
  que vuelve a recibir (su cuenta sigue de baja a propósito hasta entonces).
- `/datos/`, usuarios y claves: intactos.
</content>