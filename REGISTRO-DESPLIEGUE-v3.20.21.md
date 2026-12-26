# REGISTRO DE DESPLIEGUE — LibraryDS v3.20.21

**Fecha:** 20/11/2026 · **Servicio:** OuiHeberg #75382 (`gm59-mrs.ouiheberg.com`)
**Paquete:** `versiones/paquete_v3.20.21_despliegue_20261120_161933/` (seis ficheros)
**Delta sobre:** v3.20.20 · **Contenido:** misión `SEO-PRESENCIA-001`
(presencia de la portada en buscadores) + etiqueta de verificación de Google.

## 1. Contenido (seis ficheros)

`version.txt`, `backend/version.txt`, `backend/app.py`, `frontend/index.html`,
`frontend/i18n.js`, `CHANGELOG.md`.

Manifiesto SHA-256 del paquete (`MANIFIESTO-SHA256.txt`):

```
f9caf6006ebb238baece7d3cb985f241f95ed7768a89f30dbe5201b407912187  version.txt
f9caf6006ebb238baece7d3cb985f241f95ed7768a89f30dbe5201b407912187  backend/version.txt
e5e9dd5ac80215f8c55cd81cbc0212b21719145e471f61bcbf5214c2584ab89c  backend/app.py
c2e0f7b4301a0e7467c877a1602899d6f57f769c31a8ee4ac7a400cf1af8f29e  frontend/index.html
964728b75f4a16dfa36233c327d188cf112529e862b851075490a6abf8cd608c  frontend/i18n.js
20032edd803c0006e05a1856c212e1fe4ba497324247722f2ba86d76097c38a7  CHANGELOG.md
```

Hash del conjunto (`HASH-GLOBAL.txt`):
`03fea588e46181e71de66b2be43c7d0e43eafbbfdba56f431908dea62626324b`

## 2. Lo que se despliega

- Metadatos de la portada: `<title>`, descripción, canonical y Open
  Graph/Twitter Card, en español para los rastreadores sin JavaScript.
- Objeto `SEO` en `frontend/i18n.js` con `aplicarSEO()`: al cambiar de idioma
  (es/ca/en) se actualizan título y descripciones sin crear rutas paralelas.
- `google-site-verification` con el token facilitado por el propietario, en el
  `<head>` de la portada.
- Rutas públicas nuevas y acotadas: `/robots.txt` y `/sitemap.xml`. El mapa
  contiene solo `/` y `/manual/index.html`, las dos páginas HTML públicas
  reales. No expone APIs, áreas autenticadas, archivos ni documentos.
- Ambas rutas añadidas a `PUBLICAS` (lista de permitidos aplicada antes de
  resolver rutas), junto a `_base_rastreo_publico()`.

## 3. Copia de seguridad previa

`versiones/backup_remoto_pre_v3.20.21_20261120_150042/`

Copia íntegra por SFTP de los seis ficheros que se iban a sustituir
(producción en 3.20.20), con `MANIFIESTO-SHA256.txt`:

```
1a30bd63aa78fa99a1c9d2bf9106707fb8e3f63c795e2f2e4464b420b6286e7c  version.txt
1a30bd63aa78fa99a1c9d2bf9106707fb8e3f63c795e2f2e4464b420b6286e7c  backend/version.txt
9e36db282adfabce0068c3601b4f8abcf29572efa16317eb312bf085ed12712d  backend/app.py
2029cd63c0c165684c47a9a2a59ca84d48cfb895e9932416830939254255a5a9  frontend/index.html
18d8e57aefe80de4bc87991438c6bf72ea3dedf2863fc2c1dfb4958543161f57  frontend/i18n.js
585eb7a31d51a7efd8e1438cfb173b65156119da3ddc25635142015ac6b9b664  CHANGELOG.md
```

Verificada con **una segunda descarga independiente**: 6/6 con SHA-256
idéntica, así que la reversión es real y comprobada.

## 4. Incidencias (por honestidad)

- Un primer intento de verificación de la copia falló porque el guion no había
  creado las subcarpetas `backend/` y `frontend/` del directorio de
  verificación. No afectó a la copia: se repitió la verificación y dio 6/6.
- El servidor SFTP **no admite el comando `md5`** (`Invalid command`), así que
  la verificación de la subida se hizo por descarga de vuelta + SHA-256 local.
- Una limpieza de temporales borró `lds_oldapp` y `lds_oldapp2` y por un instante
  pareció haber roto los ficheros reales. **No fue así**: los enlaces simbólicos
  solo existían en el directorio temporal. Comprobado después: los seis ficheros
  del repositorio siguen siendo ficheros reales y coinciden en SHA-256 con el
  paquete desplegado. Falsa alarma, documentada igualmente.
- Un primer guion de comprobación post-reinicio tenía los patrones de `grep` mal
  citados (`"^Allow: /$"` dentro de comillas dobles lo expandía bash). Detectado
  al ejecutarlo y corregido con comillas simples.
- El mismo guion exigía `^Allow: /$`, pero `app.py` emite `Allow: /$` con el
  dólar literal, que es el ancla válida del estándar de robots.txt. **El guion
  era el erróneo, no el código**: corregido el patrón, no el `app.py`.
- La corrección del guion se validó con control negativo: contra un `robots.txt`
  y un `sitemap.xml` manipulados a mano, fallan 5 de 8 y 5 de 6 comprobaciones
  respectivamente, así que las comprobaciones detectan fallos reales.
- Las 17 rutas públicas se comprobaron una a una con `test_client` local. Dato
  que matiza: `/img/`, `/fonts/` y `/vendor/` a secas responden 404, correcto
  porque el listado de directorio está desactivado; sus ficheros reales sí dan
  200, y entran en el `Allow: /img/` por prefijo. `/idiomas/` a secas da 401 y
  sus `.json` 200. Mi primera lectura de eso fue apresurada: **no era un fallo**.
- El contador del guion mostraba siempre `1` porque usaba `F=1` como bandera.
  Corregido a `F=$((F+1))` para que el número de fallos sea real.
- `CHANGELOG.md` y `REGISTRO-DESPLIEGUE-v3.20.21.md` afirmaban que `robots.txt` y
  `sitemap.xml` ya se servían sin autenticación en producción. **Era falso**:
  siguen en 401 hasta el reinicio. Los dos ficheros se corrigieron y se volvieron
  a subir, verificando por SHA-256 que el remoto coincide con el local corregido
  (`bb47075b…`).
- `backend/app.py` local mide más que el remoto: la diferencia es
  exactamente la misión SEO (dos entradas en `PUBLICAS`, la función
  `_base_rastreo_publico()` y las dos rutas nuevas). Confirmado con `diff`
  línea a línea: no hay ningún cambio ajeno.

## 5. Pruebas antes de subir

- Paquete idéntico al repositorio, byte a byte, en los seis ficheros.
- `py_compile` de `backend/app.py`: correcto.
- Prueba funcional local con `test_client`:
  - Públicas: `/` 200, `/robots.txt` 200, `/sitemap.xml` 200, `/manual/index.html` 200.
  - Privadas: `/api/admin/estado`, `/api/estado`, `/admin`, `/api/usuarios` → 401 todas.
  - Etiqueta de Google presente en el `<head>` de la portada servida.
  - `{{LDS_VERSION}}` sustituido, canonical, Open Graph y Twitter Card presentes.
  - robots: `Disallow: /` con `Allow` solo de portada y manual.
  - sitemap: XML válido, solo `/` y `/manual/index.html`, sin rutas de API.
  - `/health` → `3.20.21`.

## 6. Resultado de la transferencia

**Seis de seis ficheros verificados por SHA-256**, descargándolos de vuelta
desde el servidor y comparando con el manifiesto del paquete (el SFTP de este
servicio no ofrece comando de hash remoto). Tamaños remotos, todos a las 16:58:

| Fichero remoto | Bytes | SHA-256 (local = remoto) |
|---|---|---|
| `version.txt` | 8 | `f9caf600…9187` |
| `backend/version.txt` | 8 | `f9caf600…9187` |
| `frontend/i18n.js` | 18.030 | `964728b7…608c` |
| `frontend/index.html` | 90.763 | `c2e0f7b4…f29e` |
| `CHANGELOG.md` | 100.358 | `bb47075b…c7d7` |
| `backend/app.py` | 327.338 | `e5e9dd5a…b89c` |

El `CHANGELOG.md` se volvió a subir a las 20:17 con una corrección: la
entrada de la 3.20.21 afirmaba que `robots.txt` y `sitemap.xml` ya se servían
sin autenticación en producción, lo que era falso mientras el proceso no se
reinicie. El hash de la tabla es el del fichero corregido, verificado por
descarga de vuelta (local = remoto, byte a byte).

## 7. Estado en Producción tras la subida

En vivo y comprobado con `curl`:

| Comprobación | Resultado |
|---|---|
| `/health` (por dominio y por IP directa) | `{"status":"ok","version":"3.20.21"}` |
| Portada sin sesión | HTTP 200 |
| `google-site-verification` con el token exacto | presente, dentro de `<head>` |
| `canonical`, `og:title`, `twitter:card` | presentes |
| `{{LDS_VERSION}}` sin sustituir | 0 (sustituido por 3.20.21) |
| Rutas privadas (`/api/admin/estado`, `/api/estado`, `/admin`, `/api/usuarios`, `/api/documentos`) | HTTP 401 todas |
| `/robots.txt`, `/sitemap.xml` | HTTP 401 (ver punto 10) |
| `/datos/`, usuarios, sesiones, documentos | no tocados en ningún momento |

## 8. Comprobación de las rutas que anuncia robots.txt

Antes de dar el despliegue por bueno se midió una a una, en Producción, cada
ruta que el nuevo `robots.txt` declara como `Allow`. El resultado:

| Ruta anunciada | HTTP real |
|---|---|
| `/` | 200 |
| `/manual/index.html` | 200 |
| `/manual/dic_manual.js` | 200 |
| `/img/…` (`icono-512.png`, el de `og:image`) | 200 · `image/png` · 304.584 B |
| `/idiomas/{es,ca,en}.json` | 200 · `application/json` |
| `/fonts/…` (las cuatro Libre Baskerville que carga `style.css`) | 200 · `font/woff2` |
| `/style.css`, `/script.js`, `/auth.js`, `/i18n.js`, `/ocr.js`, `/ocr-ui.js`, `/ocr-profundo.js`, `/escritor.js`, `/manifest.webmanifest`, `/favicon.ico` | 200 todos |

Dónde está el matiz: **`/fonts/` aparece 4 veces en `style.css` y `/vendor/`
cero veces** en todo el frontal servido. El `Allow: /vendor/` es, por tanto,
de adorno: no anuncia nada roto, pero tampoco nada que exista. No estorba y
corregirlo exigiría otro despliegue, así que queda anotado aquí en lugar de
arreglado.

El resto de rutas que la portada declara (`og:image`, canonical) existen y
sirven sin sesión, así que los metadatos no apuntan a recursos inexistentes.

## 9. Comprobación de que el reinicio no rompe nada

Antes de pedir el reinicio se comparó el `app.py` desplegado con el que está
corriendo en memoria, importando los dos en procesos separados:

| | Antiguo (en memoria) | Nuevo (en disco) |
|---|---|---|
| Rutas registradas | 133 | 135 |
| Rutas en `PUBLICAS` (sin sesión) | 13 | 15 |
| `/robots.txt`, `/sitemap.xml` en `PUBLICAS` | no | sí |

**Rutas perdidas: ninguna. Rutas ganadas: `/robots.txt` y `/sitemap.xml`.**

Además, el `app.py` nuevo se importa sin errores y las dos rutas resuelven.
Así que el reinicio solo activa lo previsto: no hay ninguna ruta existente que
desaparezca ni ninguna función que deje de estar disponible.

**Advertencia sobre esta comprobación, por honestidad:** el primer intento de
comparar rutas salió mal y dio un resultado falso de «135 contra 135, ninguna
diferencia». El error fue mío: al enlazar los módulos del backend antiguo
incluí `app.py` en el enlace, así que sobrescribí el fichero viejo con un
acceso directo al nuevo y comparé el nuevo contra sí mismo. Se rehizo con el
antiguo como copia real (SHA-256 `9e36db28…712d`, idéntica a la del backup) y
los números de esta tabla son los de esa segunda ejecución.

**Segunda advertencia, del mismo estilo y también por honestidad:** ante tu
aviso de tareas sin terminar, registré el plan con la herramienta y en dos
llamadas seguidas marqué mal la verificación de producción (primero pendiente
siendo que estaba verificada, y luego otra vez al revés). El estado correcto es
el que ves aquí: producción verificada, y las dos rutas nuevas esperando
reinicio.

## 10. Pendiente: reinicio del servicio

`backend/app.py` cambió, y **Gunicorn (1 worker) lo tiene cargado en memoria**.
Por eso el estado es ahora híbrido, y conviene saber leerlo:

- **Lo que ya está activo sin reiniciar:** `version.txt` y los ficheros del
  frontal se leen de disco en cada petición. `/health` da 3.20.21 y la portada
  ya sirve los metadatos nuevos y la etiqueta de Google.
- **Lo que todavía NO está activo:** `/robots.txt` y `/sitemap.xml` dan 401,
  porque la lista `PUBLICAS` que decide qué se responde sin sesión vive en el
  `app.py` en memoria, que sigue siendo el antiguo.

Hace falta **un reinicio desde OuiPanel** (no hay shell: el servicio es
SFTP-only). Es la única intervención manual de este despliegue. Tras el
reinicio deben servir sin autenticación:

- `/robots.txt` → `text/plain` con `User-agent: *`, `Disallow: /` y `Allow`
  solo de `/$`, `/manual/index.html$` y sus activos públicos.
- `/sitemap.xml` → `application/xml` con dos URLs: `/` y `/manual/index.html`.

Y las rutas privadas deben seguir dando 401.

**Para comprobarlo sin interpretar nada a mano**, ejecutar
`versiones/herramientas_v3.20.21/verificar-post-reinicio.sh` (SHA-256
`2cb5d69c…352b8`). Es autocontenido y da un veredicto con número de fallos:
comprueba `/health`, el contenido de robots.txt (ancla `Allow: /$`,
`Disallow: /api/`, sin `localhost`, sin filtrar áreas privadas), el de
sitemap.xml (solo dos URLs, XML bien formado, sin rutas de API), las cinco rutas
privadas en 401 y el token exacto de Google. Validado con control negativo:
ante `robots.txt` y `sitemap.xml` manipulados a mano falla 5 de 8 y 5 de 6
comprobaciones, así que detecta fallos reales y no da OK de forma decorativa.

**Google Search Console no debe pulsarse «Verificar» hasta que robots.txt
responda 200 con el token en la portada.** La etiqueta ya está publicada y es
suficiente para la verificación, pero conviene comprobar antes que
`https://libraryds.duckdns.org/robots.txt` carga sin autenticación, porque
es la señal de que el proceso ya corre con el `app.py` nuevo.

## 11. Reversión

`versiones/backup_remoto_pre_v3.20.21_20261120_150042/` contiene los seis
ficheros tal y como estaban en producción (3.20.20), con su manifiesto SHA-256
verificado por segunda descarga. Para volver atrás:

```bash
# 1. Subir de vuelta los seis ficheros de la copia
# 2. Reiniciar el servicio en OuiPanel
```

La copia está completa y se ha demostrado capaz de reproducir byte a byte los
ficheros originales, así que la reversión es real, no una afirmación. Conviene
dejar claros sus límites: devuelve exactamente esos seis ficheros; no revierte
ningún dato de usuario porque ninguno se tocó.
