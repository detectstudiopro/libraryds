# Preparación de despliegue — LibraryDS v2.5.11 → producción (v2.5.6)

Estado: **listo para desplegar tras autorización expresa del usuario.**
Este documento NO ejecuta nada: describe exactamente qué pasaría.

## 1. Versiones
- Local: **v2.5.11** (version.txt, backend/version.txt, `index.html` ?v=2.5.11 ×7, config.yaml del add-on 2.5.11).
- Producción: **v2.5.6** (`/health` y `version_latest` del Supervisor).

## 2. Qué se desplegaría (carga útil real de `subir.sh`)
`backend/*.py` (incluye app.py, auth.py, oauth_externo.py, stirling.py,
exportadores.py) + `backend/version.txt` + `frontend/index.html`,
`frontend/script.js`, `frontend/style.css`, `frontend/auth.js`,
`frontend/manifest.webmanifest`, `frontend/img` + `despliegue/addon/config.yaml`,
Dockerfile e iconos.

**Datos que NUNCA viajan en el paquete** (verificado línea a línea):
usuarios.json, sesiones.json, config_ia.json (clave de IA), claves_pro.json,
uploads/, eventos_seguridad.json, recuperaciones.json, vinculaciones.json,
correos_pendientes.json. Los datos viven en /share/libraryds y no se tocan.

## 3. Procedimiento (el propio del proyecto, ya ejecutado antes)
```
cd /Users/albertruiz/LibraryDS
./despliegue/subir.sh publicar "v2.5.11: correcciones funcionales (botones, visibilidad por análisis, exportaciones con estructura, rendimiento de corrección)"
```
`publicar` = sin subida de versión adicional: publica exactamente la 2.5.11
preparada. El script:
1. deja copia en el Pi: `/share/libraryds/backups/app.bak_predeploy_<timestamp>`;
2. copia el paquete a `/share/libraryds/app` y a los contextos de build
   (`/local_apps/libraryds`, `/addons/libraryds`);
3. sincroniza config.yaml, Dockerfile e iconos;
4. reinicia el add-on vía Supervisor y verifica `/health`;
5. verifica la URL pública.

## 4. Verificaciones tras desplegar (obligatorias)
- `/health` público → `{"status":"ok","version":"2.5.11"}`.
- `index.html` servido con `?v=2.5.11` (caché del iPhone renovada).
- Login tradicional funcional (el usuario con sus credenciales).
- Panel Admin: secciones nuevas (Stirling, OAuth, correo) accesibles.
- Sin errores en `/share/libraryds/app.log`.
- Subir un PDF y descargar el ⬇ Original.
- Comprobar Corrección y Exportar con resultado real.

## 5. Rollback (documentado, probado en el despliegue anterior)
1. `ssh -i ~/.ssh/mds_rpi root@192.168.0.58`
2. Restaurar la copia que deja el script:
   `cp -r /share/libraryds/backups/app.bak_predeploy_<TS>/backend/* /share/libraryds/app/backend/`
   (y `frontend/` igual).
3. Reiniciar: `curl -X POST -H "Authorization: Bearer $SUPERVISOR_TOKEN" http://supervisor/addons/local_libraryds/restart`
4. Verificar `/health`.
Alternativa local: `versiones/prod_pre_v250_20261101_005535/` (código v2.5.1
+ datos) y los `.bak_*` por fichero.

## 6. Cambios que incluye 2.5.6 → 2.5.11
- IA sin botón «Preparar texto»; «Preparar análisis» alimenta el panel.
- «Exportar» arriba a la derecha, anclado y solo con resultados.
- Exportaciones con estructura real: PDF (títulos, negritas, listas, tablas),
  DOCX nativo, HTML autocontenido, RTF/ODT con tablas, TXT estructurado.
- Corrección 1.000× más rápida (prefiltro SymSpell) con estado visible honesto.
- Sistema de botones unificado; botones dependientes del análisis ocultos
  hasta preparar (Traducciones y Consultas IA excluidas y verificadas).

## 7. Pruebas locales antes de desplegar
Baterías: 90 (regresión) + 50 (aislamiento) + 91 (auth/OAuth) + 69
(consolidación) = **300/300**. Medidas: 20 páginas de texto → 0,2 s;
manuscrito de 345.000 caracteres → 1 s. Exportaciones: 10/10 formatos con
estructura y Unicode (café, niño, €, «», …) verificados.

## 8. Riesgo conocido (observado en producción, no causado por este cambio)
El add-on estuvo caído el 1-Nov y se recuperó con reinicio autorizado.
Evidencia: 3 OOM kills del proceso de la app en dmesg (véase informe).
No se han aplicado cambios de configuración.

## 9. Autorización necesaria
Ejecutar `./despliegue/subir.sh publicar "…"` (paso 3) tras tu confirmación.
