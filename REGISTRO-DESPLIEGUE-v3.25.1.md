# REGISTRO DE DESPLIEGUE — LibraryDS v3.25.0 + v3.25.1 (vista Libro y avisos traducidos)

**Fecha:** 8 de diciembre de 2026 · **Servicio:** OuiHeberg #75382 (`a31c7d6c`)
**Versión anterior:** v3.24.1 · **Versión desplegada:** **v3.25.1**
(contiene v3.25.0, que no se había desplegado suelto)
**Autorización:** expresa del propietario («perfecto, despliega»), tras probar la
vista Libro en una instancia local real que se le abrió en el navegador
(`localhost:5002`, usuario `booklocal`, datos aislados).

## 1. Ficheros transferidos (11, verificados por SHA-256 local = remoto)

| Fichero | Bytes | SHA-256 |
|---|---|---|
| `frontend/index.html` | 93.669 | `7e2220b4246ff97b…` |
| `frontend/script.js` | 318.668 | `09cd85a3f18515e6…` |
| `frontend/style.css` | 133.915 | `b31e41196c75fbf6…` |
| `frontend/auth.js` | 111.499 | `957ed7440b0deeb5…` |
| `frontend/i18n.js` | 18.307 | `5cdae9ff1b5bf0d9…` |
| `frontend/idiomas/es.json` | 80.960 | `69b56414a3be74ac…` |
| `frontend/idiomas/ca.json` | 80.260 | `38f9c1062899d0d6…` |
| `frontend/idiomas/en.json` | 76.651 | `c4f7a2b102293e0d…` |
| `version.txt` | 7 | `969db38cec392349…` (3.25.1) |
| `backend/version.txt` | 7 | `969db38cec392349…` (3.25.1) |
| `CHANGELOG.md` | 137.789 | `ff0cb293222c023c…` |

Método: SFTP + verificación por descarga y comparación byte a byte.
**11/11 al primer intento.** `backend/app.py` **no cambia**: no hace falta
reiniciar Gunicorn. Los ficheros del frontal se sirven del disco, así que el
cambio es inmediato (si el navegador tenía la página en caché, un refresco
fuerte ⌘⇧R).

## 2. Copias de seguridad

- `versiones/backup-pre-despliegue-v3.25.1-20261208/`: los 11 ficheros reales de
  producción (v3.24.1) descargados antes de subir —reversión byte a byte—.
- Paquete: `versiones/paquete_v3.25.1-20261208/` (los mismos 11 ficheros, con el
  manifiesto de SHA del árbol de pruebas).

## 3. Lo que se despliega

### v3.25.0 · Vista LIBRO de verdad

- La vista continua de siempre pasa a llamarse **Documento** (sigue siendo la de
  por defecto y se ve igual).
- Nueva vista **Libro**: libro abierto de dos páginas con lomo, número de página,
  y paso de hoja (botones ‹ ›, clic en cada mitad, flechas ← →). La hoja gira en
  3D sobre el lomo con el dorso pintado; con movimiento reducido el cambio es
  instantáneo; en móvil, una página centrada.
- Paginación medida contra un medidor oculto con las métricas exactas de una
  página, relleno a trozos crecientes con bisección.
- Vista de lectura: el documento de verdad sigue siendo el editor; al cargar otro
  texto o aplicar una corrección estando en Libro, las páginas se recalculan.

### v3.25.1 · Avisos de sesión traducidos

- Fallo medido en producción por el propietario: el aviso Free salía con las
  claves en crudo (`free_aviso_titulo`, `free_aviso_texto`, `free_aviso_boton`,
  `free_aviso_cerrar`).
- Causa: se traducía al *llamar* y la sesión se aplicaba antes de que `i18n`
  cargara el diccionario (carrera entre dos cargas asíncronas).
- Arreglo: se traduce **al pintar**, con un único observador que repinta el aviso
  abierto si el diccionario llega tarde o cambia el idioma (y se suelta al
  cerrar); el arranque espera al diccionario solo si se puede saber que falta
  (`i18n.lista()`, nuevo) y degrada pintando si no puede cargar.
- Dos fallos más de la vista Libro, encontrados **midiéndola en un navegador
  real** (jsdom no maqueta): el medidor vivía en el `body` y medía otro ancho que
  la página (460 px frente a 416 px: el texto se salía) y al entrar en Libro con
  el marco oculto la paginación daba 0 px y dejaba el libro en una página. Los
  dos corregidos.

## 4. Comprobaciones ejecutadas tras la subida

| Comprobación | Resultado |
|---|---|
| `/health` | **200 · `{"status":"ok","version":"3.25.1"}`** |
| Portada | **200** |
| `index.html` servido | **opción `documento` del combo VISTAS presente** |
| `script.js` servido | **motor del libro presente** (`libroPaginar`, `libroGirar`) |
| `auth.js` servido | **arreglo presente** (`conDiccionario`) |
| `idiomas/es.json` servido | **`ribbon_vista_documento`** traducido |
| `robots.txt` · `sitemap.xml` | **200** · **200** |
| Rutas privadas (`/api/usuarios`) | **401** |
| Integridad | **11/11** ficheros remotos = paquete local |

Peticiones con `User-Agent: LDS-VERIFICACION-V3.25.1` (08/12/2026).

## 5. Pruebas que respaldan el despliegue

- `pruebas_frontend/vista_libro.js`: **39/39** (combo, CSS, DOM real con jsdom:
  entrar, paginar, pasar y retroceder página, teclado, campos protegidos,
  recarga al cambiar texto, idiomas).
- `pruebas_frontend/aviso_sesion.js`: **20/20** (reproduce la carrera real con el
  diccionario llegando tarde; comprueba que no queda ninguna clave en crudo).
- Resto del frontal: **725 comprobaciones en verde contra el paquete**, no contra
  elrepo. `dom_traduccion.js` necesita servidor local vivo y falla igual con el
  código de producción (verificado A/B: 9 fallos en ambos).
- Python, sin cambios: i18n 70 · regresión 90 · novedades 130.
- Medido además en un navegador real (Chrome) con el paquete servido en local:
  páginas de 357×420 sin desbordes, folios 1-2, paso y retroceso correctos y
  vuelta a la vista Documento con el texto intacto.

## 6. Pendiente del propietario (la prueba final, 1 minuto)

1. Entrar en producción (refresco fuerte ⌘⇧R por si el navegador cacheó la
   página).
2. **Comprobar que el aviso Free ya sale traducido** (era el fallo).
3. Subir un `.epub`, un `.pptx`, un `.odp` y un `.odt` reales y elegir la vista
   **Libro**: dos páginas, lomo, y se pasan con ‹ ›, clic o flechas.
4. Volver a **Documento** y confirmar que el texto sigue ahí y se puede editar.

## 7. Reversión (si hiciera)

Subir los 11 ficheros de `versiones/backup-pre-despliegue-v3.25.1-20261208/`
(mismo bucle SFTP + verificación). **No hace falta reinstalar ni reiniciar nada.**