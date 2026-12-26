# REGISTRO DE DESPLIEGUE — LibraryDS v3.20.23

**Fecha:** 21 de noviembre de 2026 · **Servicio:** OuiHeberg #75382 (`a31c7d6c`)
**Misión:** «Corrección integral, validación y despliegue de LibraryDS»
(`LOGS-GUNICORN-001` y la auditoría v3.20.21) · **Autorización:** expresa del
propietario, incluido un reinicio si hace falta.

## 1. Versiones

| | Antes | Después |
|---|---|---|
| Producción (`/health`) | **3.20.21** | **3.20.23** |
| Local (`version.txt`) | 3.20.22 | 3.20.23 |

(La 3.20.22 quedó solo en local: su frontal ya se desplegó el 21/11 sin subir
`version.txt`, así que producción nunca la declaró.)

## 2. Ficheros desplegados (10, y solo estos)

| Fichero | Qué arregla |
|---|---|
| `backend/traductor.py` | **fallo crítico**: `NameError: _es_ingles` → `POST /imagen/generar` daba HTTP 500 |
| `backend/prompt_idioma.py` (**nuevo**) | módulo hoja con la heurística, compartido sin dependencia circular |
| `backend/app.py` | usa el módulo hoja (3ª corrección: conserva el aviso de traducción) |
| `backend/novedades.py` | respaldo local Argos cuando MyMemory falla + aviso honesto de traducción incompleta |
| `frontend/script.js` | muestra el aviso de traducción incompleta (`role="status"`) |
| `frontend/style.css` | estilo del aviso (`.nov-aviso-trad`) |
| `frontend/idiomas/{es,ca,en}.json` | clave `nov_sin_traducir` en los tres idiomas |
| `version.txt`, `backend/version.txt` | 3.20.23 |

**Nada más**: ni ficheros de otros proyectos, ni `robots.txt`, ni `sitemap.xml`, ni
DNS/TLS/proxy, ni datos, ni usuarios, ni configuración de OuiPanel (salvo el
reinicio). Los modelos de Argos **no** se suben (ver §6).

Copia de seguridad previa de cada fichero sustituido:
`versiones/BACKUP-PRE-V3.20.23-20261121/` (descargados de producción por SFTP con
`MANIFIESTO-SHA256.txt`).

## 3. El fallo crítico, en corto

`traducir_prompt_generador()` llamaba a `_es_ingles`, definida solo en `app.py`.
Como `app` importa `traductor`, importarla desde allí habría sido circular: la
solución correcta fue el módulo hoja `prompt_idioma.py`, que ambos usan. Verificado
con prompt en inglés, español y catalán: **ya no hay NameError** y la respuesta es
honesta («no se pudo traducir» cuando el motor no puede, nunca una traducción
inventada).

## 4. Pruebas ejecutadas (44 baterías, antes y después)

- **Barrido completo**: 44 baterías en verde **salvo** `pruebas_auth_oauth`
  7.3 (195/196).
- **Ese fallo es preexistente, no de esta misión**: se reproduce igual en el
  sandbox de la auditoría con el código original (sin ninguno de estos cambios) y
  con las dos variantes de `app.py`. Es una carrera real de `/api/auth/nombre`
  (dos peticiones simultáneas pasan las dos la comprobación de nombre ocupado):
  `[400, 200, 200]`. Queda anotado como pendiente, con su arreglo propuesto
  (serializar comprobación + escritura con candado).
- Con el paquete instalado tal como se despliega: `pruebas_generador_imagen`
  25/25, `pruebas_novedades` en verde, `pruebas_traduccion`, `pruebas_i18n`,
  `pruebas_regresion`, `pruebas_manual`, `pruebas_literario` 70/70,
  `pruebas_cierre_correccion` 42/42, `pruebas_vision_imagen` 28/28,
  `pruebas_ocr_backend` 18/18 (también ejecutada desde `backend/`).
- **Control negativo**: con el `traductor.py` original, las comprobaciones
  nuevas fallan 6 de 6 en el texto del manual; con el corregido pasan todas.

## 5. Infraestructura de pruebas (los seis puntos)

| # | Problema | Causa raíz | Solución |
|---|---|---|---|
| 1 | `pruebas_literario` moría con `FileNotFoundError` | las fixtures viven en `~/fixtures_lds/` y el test las leía de `/tmp` (efímero) | `backend/fixtures.py` las busca en `/tmp` **y** en `~/fixtures_lds/` |
| 2 | `pruebas_cierre_correccion`, igual | ídem | ídem |
| 3 | `pruebas_ocr_backend` fallaba desde `backend/` | ruta relativa `frontend/idiomas/…` | ruta absoluta desde la raíz del repositorio |
| 4 | `pruebas_paddle_ocr_servidor` se paraba con el disco < 2 GB y lo contaba como fallo | limitación del entorno leída como defecto | aviso «LIMITACIÓN DEL ENTORNO» + **código de salida 2** (distinto de 1 = fallo real) |
| 5 | `pruebas_vision_imagen` buscaba literales obsoletos | la funcionalidad vive en claves i18n traducidas | comprueba las claves reales en es/ca/en y su uso en el JS |
| 6 | (mismo grupo que 1-2, contabilizado aparte en la auditoría) | ídem | ídem |

Si las fixtures faltan, los grupos se **omiten** con el mensaje exacto de dónde
están (convención `omitida=True` que ya usaba `pruebas_editorial`): no se cuentan
como fallos ni se inventa un texto de mentira. Verificado en los dos caminos.

## 6. Argos: estado real

| Comprobación | Resultado |
|---|---|
| Librerías (`ctranslate2` + `sentencepiece`) | instaladas, sin torch ni stanza |
| Par es→en | **no utilizable**: el único paquete publicado (1.9) trae `bpe.model` de subword-nmt, no `sentencepiece.model` |
| Par es→ca | **no publicado** por Argos |
| Par en→ca | publicado (72 MB) e **instalado y funcionando**: traduce de verdad (medido: 3,3 s) |
| Respaldo integrado | sí: cuando MyMemory falla (p. ej. HTTP 429), se prueba Argos; si no cubre el par, la viñeta se queda en su idioma **y se avisa** |
| Modelos en producción | **no se suben**: 377 MB para un par (en→ca) que el camino de Novedades nunca usa |

Conclusión honesta: la traducción local **está** integrada y probada, pero hoy no
puede cubrir es→ca ni es→en con los modelos que Argos publica. Por eso el aviso
explícito es la parte que de verdad arregla la queja del propietario.

## 7. SEO (misión activa, intacta)

No se ha tocado `robots.txt`, `sitemap.xml`, canonical, metadatos, redirecciones ni
 Search Console. Comprobado antes y después: `/robots.txt` 200 (466 B),
`/sitemap.xml` 200 (XML válido, 2 URLs), portada 200, `/manual/index.html` 200 con
los 20 capítulos. Los access log de Gunicorn activados en la misión anterior
siguen activos para poder ver las peticiones reales de Google.

## 8. Reversión

Restaurar los 10 ficheros desde `versiones/BACKUP-PRE-V3-20261121/` (estructura de
carpetas igual a la remota) por SFTP, un fichero por sesión, verificar SHA-256 y
**un solo reinicio** en OuiPanel. No hace falta reinstalar el servidor.