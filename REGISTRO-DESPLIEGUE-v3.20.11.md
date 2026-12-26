# REGISTRO DE DESPLIEGUE — LibraryDS v3.20.11

**Fecha:** 19/11/2026 · **Servicio:** OuiHeberg #75382 (`gm59-mrs.ouiheberg.com`)
**Paquete:** `versiones/paquete_v3.20.11_despliegue_20261119_013624/` (1,5 MB)
**Delta sobre:** v3.20.10 · **Origen:** verificación real del propietario

## 1. Contenido (17 ficheros)

Hashes completos en `HASH-GLOBAL.txt` del paquete. Ficheros: `version.txt`,
`backend/version.txt`, `CHANGELOG.md`, `PROGRESO.md`,
`backend/correo_envio.py`, `backend/app.py`, `backend/pruebas_correo_envio.py`,
`frontend/script.js`, `frontend/style.css`, `frontend/index.html`,
`frontend/idiomas/{es,ca,en}.json`, `pruebas_frontend/{correo_admin,
novedades_admin}.js`, `cola.json`, `REGISTRO-DESPLIEGUE-v3.20.10.md`.

**Verificación:** 15/15 ficheros comprobados por descarga con SHA-256 idéntico
al manifiesto.

## 2. Los dos arreglos

1. **El botón «📝 Gestionar novedades» era ilegible.** Medido en producción: la
   cabecera del panel es un degradado marrón oscuro que inyecta `auth.js` en
   tiempo de ejecución (gana a `style.css` por orden de llegada) y el botón
   tenía fondo transparente con texto marrón oscuro. Ahora es pastilla crema
   con texto oscuro, `max-width: 46%` y puntos suspensivos: legible y sin
   desbordar. Verificado: cabecera constante de 45 px y 68 px de margen con
   paneles de 660, 420 y 360 px.
2. **La lista de destinatarios mezclaba a quien está de baja** con una nota
   entre paréntesis: se leía como un destinatario más. Se quita de la lista; las
   bajas viven en su propia sección inferior, que es donde se reactivan.

## 3. Pruebas antes de subir

- `backend/pruebas_correo_envio.py` **88/88**.
- `pruebas_frontend/correo_admin.js` **0 fallos** (comprobación nueva: la lista
  no marca las bajas).
- `backend/pruebas_novedades.py` 121/121 · `backend/pruebas_i18n_backend.py` 6/0.

## 4. Tras el reinicio (rellenado el 19/11/2026)

- `/health` → **3.20.11** (una sola comprobación).
- Botón de la cabecera legible y sin desbordar a 660/420/360 px: **verificado**.
- Cuadro de correo abierto con la interfaz en catalán: asunto y cuerpo en
  catalán: **verificado**.
- Lista de destinatarios sin marcar las bajas: **pendiente de confirmación
  visual por el propietario** (la comprobación automática pasa).
- Envío de prueba a la cuenta del propietario: **omitido por estar de baja**,
  que es el comportamiento correcto. Queda pendiente la prueba acordada:
  reactivarla desde el panel y confirmar que el correo vuelve a llegar.
- `/datos/`, usuarios y claves: intactos.
</content>