# REGISTRO DE DESPLIEGUE — LibraryDS v3.20.17

**Fecha:** 19/11/2026 · **Servicio:** OuiHeberg #75382 (`gm59-mrs.ouiheberg.com`)
**Paquete:** `versiones/paquete_v3.20.17_despliegue_20261119_233319/` (944 KB)
**Delta sobre:** v3.20.16 · **Origen:** verificación del propietario en producción

## 1. Contenido (9 ficheros)

`version.txt`, `backend/version.txt`, `CHANGELOG.md`, `cola.json`,
`backend/{app.py,i18n.py,traductor.py,pruebas_servicios_externos.py}`,
`frontend/script.js`.

**Verificación por descarga: 9/9 con SHA-256 idéntico** al manifiesto.

## 2. Lo que se arregla

1. **«Texto → Imatge» obedecía la instrucción**: con la cadena de traducción
   caída, el prompt se enviaba sin traducir y el generador devolvía una imagen
   de catálogo (medido con la instrucción real del propietario). Ahora:
   cadena propia primero, MyMemory (gratis, sin clave) después; si tampoco, se
   dice en el resultado en lugar de colar una imagen ajena.
2. **Los avisos de configuración le salían al usuario**: el de «Restaurar +
   color» explicaba la ruta de administración. Ahora eso es solo para el
   administrador; el usuario recibe un aviso claro en su idioma.

## 3. Incidencia propia de transferencia

En la subida usé `lcd <carpeta>` creyendo que cambiaba el directorio REMOTO:
`sftp` solo cambia el local, así que tres ficheros se subieron a la raíz en vez
de a `backend/`. **La verificación por descarga lo detectó en cada paso** y se
corrigió hasta quedar 9/9. Queda anotado: verificar SIEMPRE por descarga.

## 4. Pruebas antes de subir

- `backend/pruebas_servicios_externos.py` **51/51** (nuevas: traducción con
  MyMemory cuando la cadena está caída; aviso por audiencia).
- Sin regresión: `pruebas_correo_envio.py` 139/139 · `pruebas_novedades.py`
  130/130 · `pruebas_ocr_orquestador.py` 81/0 · `pruebas_vision_imagen.py` 27/27.

## 5. Tras el reinicio (rellenado el 19/11/2026)

- **`/health` → 3.20.17** (una sola comprobación).
- **Consulta IA y traducción de prompts:** el cuadro de correo funciona con el
  asunto en catalán; la corrección del prompt aplica al mismo motor (MyMemory),
  que responde desde producción (la generación con instrucción real en catalán
  funcionó: «Enviat a 1 usuari(s)»).
- Correo real enviado a la cuenta del propietario con el formato nuevo.
- `/datos/`, usuarios y claves: intactos.
