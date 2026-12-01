# LIBRARYDS — TAREA PARA LA COLA
# Presencia en buscadores: ficha técnica de la home y rastreo

Identificador: `SEO-PRESENCIA-001` · Prioridad: **1 · dar de alta en buscadores**
Estado: **PENDIENTE** — encargo del propietario del 20/11/2026: «quiero que la
app salga en los buscadores y preparar una campaña de lanzamiento».

## 0. Lo que se pide (texto del propietario)

> «Ahora quiero que la app salga en los buscadores y preparar una campaña de
> lanzamiento. Me interesa que aparezca sobretodo como detector de IA, y
> después como traductor, creador literario, analisis Literario, Corrector
> ortográfico.»

Ese es el **orden de prioridad** que debe reflejar todo lo que se escriba:
1. Detector de IA
2. Traductor
3. Creador y análisis literario
4. Corrector ortográfico

## 1. Lo medido hoy en producción (no supuesto)

| Qué | Estado | Consecuencia |
|---|---|---|
| `<title>` de la home | **no existe** | Google inventa el título con el nombre del dominio |
| Meta descripción | existe pero dice solo «análisis literario y editorial» | obsoleto y sin las funciones nuevas |
| Open Graph / Twitter Card | **no existen** | al compartir el enlace se ve un recuadro vacío |
| `canonical` | **no existe** | Google puede indexar `/?loquesea` como otra página |
| `robots.txt` | **401 (no existe)** | los buscadores no reciben permiso de rastreo |
| `sitemap.xml` | **401 (no existe)** | no hay mapa que seguir |
| `/manual/` | público (200) ✓ | pero su texto lo escribe el JavaScript: **31 caracteres** para Google |

## 2. Lo que hay que hacer

### A. La ficha de la home (`frontend/index.html`, `<head>`)

Título, descripción, Open Graph, Twitter y `canonical`, **en los tres idiomas**,
con este orden:

- es: *«LibraryDS · Detector de IA, traductor, análisis literario y corrector en un solo taller»*
- ca: *«LibraryDS · Detector d'IA, traductor, anàlisi literària i corrector en un sol taller»*
- en: *«LibraryDS · AI detector, translator, literary analysis and proofreading in one workshop»*

Y la descripción nombrando las cuatro funciones con lo que de verdad hace
(detector de autoría IA con evidencias, 14 idiomas, análisis literario y
editorial, corrección) y el coste 0.

### B. Rastreo público (rutas nuevas en `backend/app.py`)

- `/robots.txt` → `User-agent: * / Disallow: /api/ /` más el `Sitemap:`
- `/sitemap.xml` → la home, el manual y las pantallas públicas que convenga
- Dos rutas **públicas** (hoy `/robots.txt` cae en el 401 de `_proteger`)

### C. Alta en buscadores (cuando A y B estén)

- Google Search Console y Bing Webmaster Tools con el dominio verificado
  (registro DNS o fichero) — **lo hace el propietario**: requiere acceso a su
  proveedor de dominio.
- Enviar el sitemap desde las dos consolas.

## 3. Criterios de aceptación

- Ver `curl -s https://libraryds.duckdns.org/` y encontrar título,
  descripción, Open Graph y canonical, en los tres idiomas.
- `curl /robots.txt` y `/sitemap.xml` devuelven 200 sin sesión.
- Compartir el enlace en un chat enseña título, descripción y logo.
- Sin romper nada más: el panel de Administración sigue pidiendo sesión.

## 4. Cómo se comprueba (sin suposiciones)

Antes de tocar: un script que saque el `<head>` de producción y compare con lo
que se pide. Después: el mismo script, sobre producción ya desplegada.
