# REVERSION.md — cómo volver atrás (sin Git)

El repositorio local **no tiene Git** (`git rev-parse` falla), así que la
reversión se hace con copias hechas **antes** de cada cambio importante.
Producción **no se toca**: sigue en v3.15.5 y todo esto es local.

> **Estado real de las copias (14/11/2026).** Las carpetas
> `~/LibraryDS-BACKUPS/` citadas en versiones anteriores de este documento
> **ya no existen** (se perdieron al limpiarse el disco). Las copias
> VIGENTES están en `versiones/` del propio repositorio.

## Copias disponibles (ubicaciones reales)

| Copia | Estado que contiene |
|---|---|
| `versiones/paquete_v3.18.0_despliegue_<fecha>/` | **v3.18.0 lista para instalar en OuiHeberg**: 211/211 verificadas, sin datos ni credenciales, con `LEEME.txt` de instalación y reversión |
| `versiones/copia_pre_cred_cierre_v3.17.1_20261114_215056/` | v3.17.1 exacta antes del cierre de credenciales (245/245) |
| `versiones/paquete_v3.17.1_local_20261114_210039/` | v3.17.1 **limpia y auditada**: 197/197 sin `uploads/`, `secrets/`, `datos/`, JSON de datos ni `.bak` |
| `versiones/copia_pre_cierres_v3.17.0_20261114_163427/` | v3.17.0 exacta antes de los cierres pendientes (196/196) |
| `versiones/copia_pre_saneamiento_v3.16.0_20261114_074811/` | v3.16.0 exacta antes del saneamiento (1428/1428) |
| `versiones/paquete_v3.16.0_limpio_20261114_080528/` | v3.16.0 limpia, sin credenciales (1338/1338; conserva `uploads/`) |
| `versiones/paquete_v3.16.0_local_20261113_003124/` | fin del bloque 1 |
| `versiones/paquete_v3.16.0_local_20261113_013423/` | fin del bloque 2 |
| `versiones/paquete_v3.15.5_local_20261112_212556/` | v3.15.5 local (equivalente a producción) |
| `versiones/referencia_produccion_v3.15.4_20261112_213826/` | foto de producción v3.15.4 |
| `.backups/*.tar.gz` | copias antiguas (oct–nov 2026) **saneadas**: sin credenciales ni datos |

> **Limpieza del 14/11/2026 22:00.** Se eliminaron cinco paquetes que
> contenían la credencial NVIDIA y documentos de usuario
> (`paquete_v3.16.0_local_20261113_043039/070035/081838`,
> `paquete_v3.16.0_local_20261114_042348`,
> `paquete_v3.17.0_local_20261114_095402`) y se sanearon en su sitio la copia
> previa al saneamiento y tres `.tar.gz` antiguos. Acta completa (qué, por qué y
> con qué alternativa) en `versiones/EVIDENCIA-LIMPIEZA-SECRETOS-20261114.md`.
> Los datos legítimos del árbol de trabajo (cuentas, sesiones, `uploads/`,
> `datos/`, `config_ia.json`, `secrets/`) **siguen intactos**.

Cada paquete trae `MANIFEST_SHA256.txt`: verifícalo con
`shasum -a 256 -c MANIFEST_SHA256.txt` dentro de la carpeta.

## Volver a un estado anterior

1. Copia de seguridad del estado actual (por si acaso):

   ```bash
   BAK=versiones/copia_manual_$(date +%Y%m%d_%H%M%S)
   mkdir -p "$BAK"
   cp -r backend frontend pruebas_frontend *.md version.txt "$BAK/"
   ```

2. Restaurar la copia elegida (ejemplo: v3.16.0 antes del saneamiento):

   ```bash
   cd /Users/albertruiz/LibraryDS
   rm -rf backend frontend pruebas_frontend
   cp -r versiones/copia_pre_saneamiento_v3.16.0_20261114_074811/{backend,frontend,pruebas_frontend} .
   cp versiones/copia_pre_saneamiento_v3.16.0_20261114_074811/*.md .
   cp versiones/copia_pre_saneamiento_v3.16.0_20261114_074811/version.txt .
   ```

3. Comprobar que arranca y que las pruebas siguen en verde:

   ```bash
   /usr/local/bin/python3 backend/pruebas_regresion.py
   /usr/local/bin/python3 backend/pruebas_escritor.py
   ```

## Los datos NO están en los paquetes

Las cuentas, sesiones y la clave IA viven en el árbol de trabajo
(`backend/usuarios.json`, `sesiones.json`, `config_ia.json`,
`free_prueba.json`) o en tu `LDS_DATOS` aislada. **Una reversión del
código no borra contenido**, pero si tu `LDS_DATOS` apuntaba a
`backend/`, restáuralos aparte:

```bash
cp backend/config_ia.json backend/usuarios.json \
   backend/sesiones.json backend/free_prueba.json <destino>/
```

El procedimiento detallado (qué copiar y cómo) está en el `LEEME.txt`
de cada paquete limpio.

## Notas

- **Auditoría de secretos (14/11/2026).** Tras la limpieza, **ninguna copia ni
  paquete contiene credenciales** (barrido con `find` y `tar -tzf` sobre
  `versiones/` y `.backups/`: 0 coincidencias). Los ficheros saneados conservan
  su utilidad de recuperación de código; el acta está en
  `versiones/EVIDENCIA-LIMPIEZA-SECRETOS-20261114.md`.
- **Clave NVIDIA sin rotar (bloqueo documentado).** Procedimiento listo en
  `Registro-de-continuidad-y-decisiones.md` § «Rotación de credenciales»: falta
  una clave nueva que solo puede generar el propietario. La clave del Llavero
  (`ia_nvidia`) y la del fichero son **distintas**; la rotación debe actualizar
  ambas. La de Groq (`config_ia.json`) es de otro proveedor y se trata aparte.
- `~/fixtures_lds/` guarda las fixtures de `pruebas_literario` (documentos del
  propietario): nunca entran en paquetes.
- Producción (v3.15.5, servidor OuiHeberg) tiene su propio procedimiento
  en `DESPLIEGUE-v3.15.5.md`.

## Continuidad: documentos que faltaban y ya existen

- `02-LibraryDS-Estado-y-continuidad.md` — estado y continuidad específicos.
- `Registro-de-continuidad-y-decisiones.md` — decisiones vigentes y procedimiento
  de rotación de credenciales.

Estaban citados por el encargo pero no existían en el repositorio (discrepancia
registrada en `ESCRITOR-SEGUIMIENTO.md` IDs 002/003). Se conserva el historial
anterior en su sitio.
## Instalar la versión local en OuiHeberg (procedimiento completo)

Está escrito paso a paso (con revertir) en el `LEEME.txt` del paquete de
despliegue. Resumen:

1. Copia de seguridad de producción en OuiPanel (`backup_v3.15.5_<fecha>/`).
2. Transferir por SFTP **solo** código: `backend/*.py`, `frontend/*`,
   `requirements.txt` (no cambia en 3.18.0) y `version.txt`.
3. **Nunca** transferir `usuarios.json`, `sesiones.json`, `config_ia.json`,
   `secrets/`, `uploads/` ni `datos/`.
4. Reiniciar la aplicación en OuiPanel (**solo el propietario**).
5. Comprobar: `curl https://libraryds.duckdns.org/health` → v3.18.0;
   `/api/auth/oauth/estado` → google y Microsoft `true`, apple `false`.
6. Reversión: devolver la copia de `backup_v3.15.5_<fecha>/`, reiniciar y
   comprobar que `/health` responde 3.15.5. Los datos no se tocan.

Dependencias: **3.18.0 no añade ninguna** (CSV/XLSX/ODS se leen con la
biblioteca estándar). El OCR del servidor sigue siendo RapidOCR por pip
(`pypdfium2` + `rapidocr-onnxruntime` en `requirements.txt`).

## Trabajo del 15/11/2026 (v3.18.1)

Añadidos: `backend/modelos_ia.py`, `backend/servicios_externos.py`,
`backend/pruebas_servicios_externos.py`, `backend/pruebas_fiabilidad.py` e
`infraestructura-central-ia-universal.md`. Modificados: `backend/app.py`
(Vireonix como alternativa de Escritor IA; PixelSter en imágenes; ClipSnap en
restauración; catálogo de modelos), `backend/ocr_orquestador.py` (motor de visión
configurable), `backend/editorial_analisis.py` y `backend/literario_analisis.py`
(modelo leído del catálogo; nueva contradicción demostrable).
