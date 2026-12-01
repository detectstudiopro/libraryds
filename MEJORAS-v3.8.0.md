# Mejoras v3.8.0 — i18n en caliente, OCR de fotos en PDF y cabecera

**Estado: terminado y probado en LOCAL. NO desplegado en producción.**

## 1. Versión

`3.7.0 → 3.8.0` (cambios de código en `frontend/` y `backend/ocr_local.py`).

## 2. Causa raíz de cada problema

### Mejora 1 · textos que se quedaban en el idioma anterior

**No era un problema de dos cadenas, sino del mecanismo.**

`i18n.registrar()` avisaba a un único observador (`_ldsRepintarTextosDinamicos`)
que repintaba una lista escrita a mano: estados vacíos, glosario, texto de reserva
del resultado y fuente del documento. **Todo lo demás se quedaba con el idioma
con el que se pintó.**

El síntoma que se veía («Sense contingut encara» al pasar a español) venía del
contador de palabras, pero el mismo hueco afectaba a:

| Texto | Pintado por |
|---|---|
| contador de palabras / caracteres | `actualizarContador()` |
| nombre del archivo cargado y enlace «⬇ Original» | `cargarArchivo()` / `mostrarLinkOriginal()` |
| contadores de la corrección (errores, sugerencias, marcador de progreso, error) | `ejecutarCorreccion()` |
| resultado de la traducción (progreso, avisos, dificultad) | `ejecutarTraduccion()` |
| marcador de posición y resultados de la lupa | `paletaRender()` / `paletaAbrir()` |
| botón de exportar, generar imagen, guardar configuración | varias |

Además, **26 textos visibles estaban fijos en español** dentro de esos pintadores
(no los toca `aplicarDOM` porque no están en el HTML).

### Mejora 2 · «error de carga» al subir una foto en PDF

El recorrido del OCR funcionaba: PDF convencional → páginas sin texto → RapidOCR.
Con PDF correctos, foto de una página, de alta resolución, girada, de tres
páginas y mixto **todos se reconocen**. El fallo estaba en el motor:

1. **El plazo de tiempo solo se comprobaba ENTRE páginas.** Una sola página
   bastaba para pasarse horas: con Gunicorn en `--timeout 180`, la petición
   moría y el usuario veía «error de carga» y «Sin contenido todavía».
2. **La imagen se entregaba al motor sin normalizar su tamaño.** Un PDF que
   declara la página con el tamaño en píxeles produce imágenes gigantes y
   RapidOCR tarda minutos. Medido: **514 s** frente a 4,6 s tras corregirlo.

### Mejora 3 · selector de idioma y lupa en la esquina

Estaban en `.header-actions` (arriba a la derecha), lejos del título y de la
versión. Había que agruparlos debajo de la versión.

## 3. Solución implementada

### Mejora 1 · mecanismo, no parche

- **Registro único `LDS_REPINTAR`** de funciones repintables, con
  `ldsRegistrarRepintado(fn)`. El observador recorre el registro completo
  (`LDS_REPINTAR.forEach(fn => _ldsRepintarSeguro(fn))`) en lugar de una lista
  escrita a mano: un pintador nuevo ya no puede quedarse fuera.
- **8 repintadores registrados**: contador, nombre del archivo y enlace del
  original, contadores y marcas de la corrección, paleta de la lupa, salida del
  modo lectura, administración y estado de Stirling.
- **Resultados recordados** (`_ldsUltimaCorreccion`) para repintar la corrección
  sin volver a pedirla; la traducción se vuelve a pedir, igual que los análisis.
- **40+ textos fijos en español** pasados a claves `_t()`, con las claves nuevas
  en es, ca y en (760 claves por idioma, las mismas en los tres).
- La pantalla de acceso se traduce **al crearse** (`aplicarDOM`), no solo al
  cambiar de idioma.

### Mejora 2 · acotar el tiempo y normalizar la imagen

- `_normalizar_imagen()`: la imagen se reduce para que su lado mayor no pase de
  `lado_max_px` (**2200 px** por defecto, configurable y con clamp 600–6000).
- Plazo total del documento comprobado **antes y después** de cada página; si se
  agota, se entrega lo reconocido hasta entonces con `limite: "tiempo"`.
- Cada página se renderiza dentro de su propio `try/except`: una página que no
  se puede renderizar se anota y se continúa con las demás.
- `_reconocer()` recibe el plazo y comprueba antes de empezar.

### Mejora 3 · cabecera

Nueva barra `.app-titulo-barra` dentro de `.app-titulo`, **debajo de la
versión**, con el selector de idioma y la lupa agrupados y alineados. El botón
de administración sigue en la esquina. Sin duplicados, mismos identificadores,
mismos eventos, mismos permisos. Adaptación a móvil (≤480 px) con los dos
controles más compactos y 44 px de objetivo táctil.

## 4. Archivos modificados

| Fichero | Cambio |
|---|---|
| `frontend/script.js` | registro de repintado, repintadores, 40+ textos traducidos |
| `frontend/style.css` | estilos de la barra de la cabecera (+responsive) |
| `frontend/index.html` | cabecera reorganizada (Mejora 3) |
| `backend/ocr_local.py` | normalización de imagen, plazo por página, render aislado, `lado_max_px` |
| `frontend/idiomas/{es,ca,en}.json` | +35 claves cada uno |
| `version.txt`, `backend/version.txt` | 3.7.0 → 3.8.0 |

## 5. Pruebas ejecutadas (todas en local, puerto 5002)

| Batería | Resultado |
|---|---|
| regresión | 90/0 |
| consolidación | 69/0 |
| i18n | 70/0 |
| i18n_backend | 6/0 |
| OCR backend | 18/0 |
| free trial | 36/0 |
| auth/oauth | 95/0 |
| idiomas | 34/0 |
| cierre de corrección | 42/0 |
| frontal (node) | 34/0 |
| **propia de las tres mejoras** | **32/0** |

### Mejora 1 · comprobado en el navegador

Con documento cargado y corrección ejecutada, cambiando es → ca → es → ca → en → es
**sin recargar**:

| Texto | es | ca | en |
|---|---|---|---|
| contador | 600 palabras · 2879 caracteres | 600 paraules · 2879 caràcters | 600 words · 2879 characters |
| nombre del archivo | (cargado) | (carregat) | (loaded) |
| contador de corrección | Errores · Sugerencias · Revisar | Errors · Suggeriments · Revisar | Errors · Suggestions · Revisar |
| título de las marcas de error | 1 sugerencia(s) | 1 suggeriment(s) | 1 suggestion(s) |
| fuente del documento | Documento cargado… | Document carregat… | Document loaded… |

### Mejora 2 · comprobado con subidas reales

| Caso | Resultado |
|---|---|
| foto de cartel, 1 página | OCR rapidocr, 6,5 s, 30 caracteres |
| foto de alta resolución (430 ppp) | OCR rapidocr, 4,3 s, 41 caracteres (antes: 514 s) |
| foto girada 90° | OCR rapidocr, 5,4 s, reconocimiento parcial («puerta») |
| escaneado de 3 páginas | OCR rapidocr, 12,3 s, 3 páginas, 98 caracteres |
| texto seleccionable, 2 páginas | **sin OCR**, extracción convencional, 50 palabras |
| PDF mixto | OCR solo en la página sin texto (1 página), texto de las dos vías |
| texto OCR → los 4 módulos | Corrección, Literario, Editorial y Traducción: HTTP 200 |
| original intacto | MD5 remoto == MD5 local (comprobado en producción y local) |

### Mejora 3 · comprobado en el navegador

- Versión en `y=74`, barra nueva en `y=104`: **justo debajo**.
- selector de idioma (115 px) y lupa (40×40) alineados, agrupados, sin duplicados.
- Botón de administración sigue en la esquina superior derecha.
- Las 7 pestañas (Documento, Editorial, Literario, Corrección, Traducciones, IA,
  Consultas) se abren correctamente y **la consola no registra ningún error**.
- Cambio de idioma desde la nueva posición: funciona (3 opciones, Català
  seleccionable).
- Lupa desde la nueva posición: abre la paleta con su marcador de posición.

## 6. Limitaciones conocidas

1. **Safari**: este banco de pruebas es Chromium. Las mitigaciones específicas
   de Safari están aplicadas (texto de 16 px en campos, `-webkit-text-size-adjust`,
   áreas seguras, objetivos táctiles de 44 px medidos), pero la confirmación en
   iPhone es del usuario.
2. **Foto girada**: RapidOCR reconoce parcialmente el texto girado 90° («puerta»
   de «No bloquear la puerta»). Es una limitación del motor, no del flujo.
3. **El fichero exacto del usuario** («Prueba ocr.pdf») no está disponible: la
   causa raíz se reprodujo con PDF de MediaBox enorme (514 s → timeout de
   Gunicorn → «error de carga»), que es el único mecanismo que produce ese
   síntoma en lugar de un mensaje concreto.
4. **Reinicio**: estos cambios **sí** lo requerirían en producción, porque
   incluyen `backend/ocr_local.py`. Los de solo frontal (HTML/CSS/JS) no.

## 7. Copias de seguridad

- `COPIA-ANTES-REDISENO-LOGIN-20261109-025305/` (anterior a v3.7.0).
- `/tmp/lds_script_antes.js`, `/tmp/lds_es_antes.json`, `/tmp/lds_ocr_local_roto.py`
  (estados intermedios de esta sesión).
- El paquete `/Users/albertruiz/LibraryDS-OuiHeberg/` está sincronizado con el
  repo y listo para desplegar cuando el usuario lo autorice.

---

# Ampliación de v3.8.0 (9 nov, tarde) · formatos de imagen, calidad del OCR y cabecera

## 1. Imágenes sueltas: PNG, TIFF, JP2, HEIC, EXR

Antes la aplicación respondía «Formato no soportado» a cualquier imagen. Se ha
añadido la rama `_texto_de_imagen()`: la imagen va directa al OCR del servidor y
el texto reconocido se incorpora al documento como con los PDF.

Resultado con los ficheros reales del usuario (foto del cartel «Camins i senders
del Garraf», 5712x4284):

| Formato | Resultado |
|---|---|
| **PNG** | ✔ OCR rapidocr · 4.011 → **8.318 caracteres** · 353 → 1.186 palabras |
| **TIFF** | ✔ OCR rapidocr · 4.011 caracteres |
| **JP2 (JPEG 2000)** | ✔ OCR rapidocr · 3.976 caracteres |
| **HEIC** (fotos del iPhone) | ✗ mensaje claro: hace falta el componente `pillow-heif` |
| **EXR** (OpenEXR) | ✗ mensaje claro: Pillow no lee formato OpenEXR |

## 2. Por qué se perdía texto (y cómo se ha corregido)

Medido con la misma foto:

| Estrategia | Tiempo | Texto |
|---|---|---|
| nativa 5712 px | 38,6 s | 4.011 caracteres |
| reducida a 2200 px (lo que hacía) | 20,3 s | 4.011 caracteres |
| **por teselas de 2200 px con solape** | **73,8 s** | **8.318 caracteres** |

Reducir no perdía nada frente a la nativa, pero perdía la **letra pequeña** (el
mapa, los pies de foto): las teselas la leen a resolución completa.

Implementado `_reconocer_teselas()` con dos protecciones:
- **plazo total** comprobado antes de cada tesela: si se agota, se entrega lo
  reconocido hasta ahí (nunca se cuelga la petición);
- **deduplicación** por línea normalizada: el solape del 15 % no produce texto
  repetido que luego vería el módulo de corrección.

La decisión de trocear se toma con la imagen **original**, antes de reducirla
(comprobarlo después era un error: la imagen ya venía reducida y nunca entraba
en teselas).

Ajustes nuevos del motor: `exhaustivo` (SÍ/NO, por defecto SÍ) y `tiempo_max`
90 → **150 s** (cabe en el `--timeout 180` de Gunicorn).

## 3. Límite de subida: 48 → 128 MB

El fichero real del usuario pesa 48,5 MB, así que con el límite de 48 MB ni
entraba. El servidor responde ahora `codigo: "archivo_grande"` y el límite, y el
frontal muestra el mensaje **traducido** en lugar de «error de carga» a secas
(antes leía solo `datos.detail`, pero este error llega en `datos.error`).

## 4. Cabecera: controles integrados y pestañas legibles

- Selector de idioma, lupa, «Mi cuenta» y «Cerrar sesión»: **fondo y bordo
  transparentes** (antes se veían como bloques). Se reconocen como controles por
  el hover, el foco y el borde que aparece al pasar el ratón.
- Pestañas sin foco: `#d7ccc8` → **crema** con opacidad .82 (antes costaba leer
  qué decía cada una).
- Las 7 pestañas tienen **descripción** y todas la muestran **debajo del título,
  en la misma columna** (antes `Documento` la ponía debajo y las otras seis la
  ponían a la derecha, con el título estirado hasta 144 px).
- La versión de los recursos subió a `?v=3.8.0`: sin eso el navegador servía el
  CSS y el JS antiguos de su caché y **ningún cambio se veía**.

## 5. Verificado en el navegador

| Control | Estado medido |
|---|---|
| selector de idioma | fondo `rgba(0,0,0,0)` · borde invisible · opacidad .82 |
| lupa | fondo `rgba(0,0,0,0)` · borde invisible · opacidad .82 |
| Mi cuenta / Cerrar sesión | fondo `rgba(0,0,0,0)` · borde invisible · opacidad .82 |
| pestaña sin foco | `rgb(250,246,233)` · opacidad .82 |
| barra idioma+lupa | debajo de la versión (y=112 frente a y=107) |
| descripciones | 7 de 7 paneles |
| consola | sin errores |

## 6. Limitaciones

- **HEIC** y **EXR** requieren componentes que no están instalados
  (`pillow-heif` para HEIC; no hay sopido ligero de OpenEXR). El mensaje lo dice
  y sugiere convertir a JPG/PNG.
- **Foto girada 90°**: RapidOCR reconoce solo parcialmente el texto girado.
- Una foto de gran tamaño con mucho texto pequeño tarda ~75 s (cabe en el plazo,
  pero se nota).

---

# 🔴 Corrección v3.8.1 — fallo real detectado al validar en producción

## El fallo

Con v3.8.0 desplegada, la subida de la foto real (32 MB, 5712x4284) devolvió
**HTTP 504 a los 91,3 s**. Los cuatro módulos y el motor nuevo funcionaban
(`/health` 200, `version 3.8.0`, motor `léxico 300000 + 43 reglas`), pero el OCR
por teselas no cabía en el tiempo de la petición.

## Causa raíz (dos partes)

1. **El plazo útil no es el de Gunicorn (180 s) sino el del PROXY** de OuiHeberg
   (openresty), que corta en ~90 s. El plazo del OCR estaba en 150 s: el
   reconocimiento seguía trabajando cuando el proxy ya había colgado.
2. **Las teselas SUSTITUÍAN a la pasada única**: si el plazo se agotaba a mitad,
   el usuario se quedaba con menos texto que con la pasada rápida.

## Solución (v3.8.1)

- **Pasada única primero, teselas después**: la pasada sobre la imagen reducida
  (~20 s) se ejecuta siempre y garantiza texto; las teselas solo se añaden si la
  imagen es grande y **queda plazo**, uniende y deduplicando ambas.
- `tiempo_max` 150 → **45 s**: a los 45 s de reconocimiento hay que sumar la
  subida del fichero, así que es el techo que cabe con margen real.

## Medido en local con la foto del usuario

| Ajuste | Tiempo total | Texto | Letra pequeña |
|---|---|---|---|
| v3.8.0 (teselas, 150 s) | 74 s · **504 en producción** | 8.318 | sí |
| v3.8.1 (45 s) | **63,7 s** | 5.298 | **sí** |
| v3.8.1 (60 s, solo como referencia) | 67,5 s | 9.250 | sí |

El ajuste está en Administración (`ocr_local_tiempo_max`): quien quiera más
texto puede subirlo hasta 300 s, y quien prefiera rapidez puede poner
`ocr_local_exhaustivo` en NO (pasada única, ~20 s).

## Estado

- Subido y verificado por MD5: `backend/ocr_local.py` (23.180 B),
  `backend/version.txt` y `version.txt` (3 de 3).
- Versión en disco: **3.8.1**.
- `/datos/` intacto: `usuarios.json` (690 B, 8 nov), `config_ia.json`,
  `eventos_seguridad.json` sin cambios.
- **Pendiente: un reinicio** para que el plazo nuevo entre en memoria.
