# LIBRARYDS — MISIÓN PARA LA COLA
# Lanzamiento de LibraryDS: buscadores y campaña

Identificador: `LANZAMIENTO-CAMPANA-001` · Prioridad: **alta**
Estado: **PENDIENTE** — encargo del propietario del 20/11/2026:
«guárdalo en cola, para preparar el lanzamiento de LibraryDS».
Se apoya en `SEO-PRESENCIA-001` y `SEO-MANUAL-PUBLICO-001`.

## 0. Lo que pide el propietario (texto)

> «Ahora quiero que la app salga en los buscadores y preparar una campaña de
> lanzamiento. Me interesa que aparezca sobretodo como detector de IA, y
> después como traductor, creador literario, analisis Literario, Corrector
> ortográfico.»

**Orden de prioridad obligatorio en todo lo que se escriba:**
1. **Detector de IA**
2. **Traductor**
3. **Creador / análisis literario**
4. **Corrector ortográfico**

## 1. Lo medido en producción (20/11/2026, antes de proponer nada)

| Qué | Estado |
|---|---|
| `<title>` de la portada | no existe |
| Open Graph / Twitter Card | no existen |
| `canonical` | no existe |
| `robots.txt` | 401 (no existe) |
| `sitemap.xml` | 401 (no existe) |
| Meta descripción | existe pero está obsoleta: solo habla de análisis literario |
| `/manual/` (público) | su texto lo escribe el JavaScript: **31 caracteres** para Google |

## 2. Las tres piezas del lanzamiento

### A. La ficha (tarea `SEO-PRESENCIA-001`)
Título + descripción + Open Graph + `canonical` en **es/ca/en** con el orden
pedido, más `robots.txt` y `sitemap.xml` públicos.

### B. El manual visible para los buscadores (tarea `SEO-MANUAL-PUBLICO-001`)
14 capítulos ya escritos que Google no ve porque los monta el JavaScript.
Servirlos como texto real en el HTML.

### C. Los mensajes de campaña (esta tarea)
Un documento con, para cada función y en los tres idiomas:
- ** qué hace de verdad** (nada inventado),
- **para quién**,
- **la prueba** de que funciona (por ejemplo: el informe del detector con sus
  evidencias, los 14 idiomas del traductor).

Borrador de la frase principal (a pulir con el propietario):

- es: *«LibraryDS · Detector de IA, traductor, análisis literario y corrector en un solo taller»*
- ca: *«LibraryDS · Detector d'IA, traductor, anàlisi literària i corrector en un sol taller»*
- en: *«LibraryDS · AI detector, translator, literary analysis and proofreading in one workshop»*

## 3. El alta, que la hace el propietario

Dar de alta `libraryds.duckdns.org` en **Google Search Console** y **Bing
Webmaster Tools** (verificación por DNS en el proveedor del dominio). Cuando
esté hecho, se envía el sitemap desde las dos consolas y el rastreo entra.

## 4. Criterios de aceptación

- La portada muestra, en los tres idiomas, título, descripción y Open Graph con
  el orden pedido.
- `robots.txt` y `sitemap.xml` dan 200 sin sesión.
- El manual tiene texto real en el HTML y enlaza cada función.
- Existe el documento de campaña en los tres idiomas, sin afirmaciones que la
  app no pueda demostrar.
- Search Console y Bing dados de alta con el sitemap enviado.
