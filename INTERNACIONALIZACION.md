# Internacionalización de la interfaz — ES · CA · EN (v2.5.16)

## 1. Qué hay ahora

La interfaz de LibraryDS está traducida a **español, catalán e inglés** con un
sistema propio, sin dependencias externas.

| Pieza | Fichero | Qué hace |
|---|---|---|
| Diccionarios | `frontend/idiomas/{es,ca,en}.json` | 360 claves por idioma, JSON plano |
| Generador | `despliegue/generar_diccionarios_i18n.py` | escribe los tres desde una sola estructura |
| Cargador + gestor | `frontend/i18n.js` | caché, observadores, `_t()`, persistencia |
| Marcas | `data-i18n` / `-placeholder` / `-title` | en `index.html` y en las cadenas de `auth.js` |
| Aplicador | `despliegue/aplicar_i18n_html.py` | marca el HTML sin romperlo |
| Selector | Administración → «Idioma de interfaz» | cambia el idioma **sin recargar** |
| Batería | `backend/pruebas_i18n.py` | 37 comprobaciones |

## 2. Arquitectura (tomada de DetectStudio, adaptada a la web)

DetectStudio resuelve la i18n con diccionarios JSON planos, un cargador, un
gestor observador y un método `actualizar_idioma()` por panel. Aquí se mantiene
esa arquitectura con las equivalencias web:

| DetectStudio (Qt) | LibraryDS (web) |
|---|---|
| `recursos/idiomas/{es,ca,en}.json` | `frontend/idiomas/{es,ca,en}.json` |
| `CargadorIdiomas.cargar(codigo)` | `i18n.js → cargar()` con caché |
| `GestorIdioma` (observador) | `i18n.js → registrar()/notificar()` |
| `actualizar_idioma()` por panel | `aplicarDOM()` + MutationObserver |
| `_t()` tolerante | `_t()` tolerante (mismo comportamiento) |
| Sin persistir en escritorio | `localStorage['ls_idioma']` + respaldo `es` |
| Emojis fuera del diccionario | Los emojis van DENTRO del valor: es una decisión tomada aquí porque el HTML de LibraryDS ya llevaba el emoji pegado a la etiqueta y separarlo habría cambiado la geometría de nav y ribbon |

## 3. Reglas que se cumplen

1. **Un solo cargador**: `i18n.js` se carga antes que `script.js` y `auth.js`,
   porque ellos usan `_t()` al renderizar.
2. **Mismas claves y mismo orden** en los tres idiomas: lo garantiza el
   generador, no la edición a mano. La batería lo comprueba (2.1–2.4).
3. **Sin valores vacíos** ni claves ausentes (2.5–2.7): los placeholders `{x}`
   coinciden entre idiomas, porque el código pasa los mismos campos.
4. **`_t()` tolerante**: si la clave no existe devuelve la propia clave; si los
   campos no cuadran, deja el texto sin sustituir. Nunca un hueco en blanco.
5. **Idioma de respaldo**: preferencia inválida o diccionario que no carga → `es`.
6. **Sin recargar**: `cambiar()` reescribe el DOM y avisa a los observadores.
7. **Persistencia**: `localStorage['ls_idioma']`; sobrevive a recargar y a
   cerrar/abrir sesión (verificado en navegador).
8. **Componentes dinámicos**: el `MutationObserver` traduce los modales en
   cuanto se crean, de modo que un diálogo nunca aparece a medio traducir.

## 4. Cobertura

**Estático (`index.html`)**: navegación (7 pestañas), ribbon completo
(portapapeles, texto, párrafo, estilos, revisar, vistas, ayuda), botones,
selectores de vista y de fuente, los 7 paneles con sus títulos, etiquetas,
estados vacíos y textos de ayuda; panel de Administración con sus 8 secciones
(idioma, pestañas, servidor, claves Pro, IA, Stirling, registro, acceso
Google/Apple, correo).

**Dinámico (JavaScript)**:
- pantalla de acceso completa (`auth.js`): usuario, contraseña, «Entrar»,
  «¿He olvidado mi contraseña?», recuperación, clave Pro, Google/Apple;
- flujo Free íntegro (`auth.js`): título, correo, «Enviarme un código», código,
  «Verificar y entrar», «Enviar otro código», «Entrar como Free»;
- diálogos de `script.js`: lectura en voz alta, ortografía, recuento, idioma,
  comentarios, portapapeles, color, resaltado, ayuda;
- mensajes y estados: documento vacío, sin texto que analizar/traducir/corregir,
  «Pensando…», «Generando…», «Traduciendo…», contadores de errores y sugerencias;
- aviso de varios idiomas en corrección (hereda del Bloque C).

**No se traduce** (correcto): nombres de idioma en su propio idioma
(`English`, `Català`, `Français`…), tipografías del editor, letras de formato
del ribbon (B/I/U/S), iconos, identificadores técnicos, extensiones y nombres de
modelo.

## 5. Separación de los tres «idiomas»

| Concepto | Quién lo decide | Dónde vive |
|---|---|---|
| **Idioma de interfaz** (ES/CA/EN) | el usuario | `i18n.js` + `ls_idioma` |
| **Idioma del documento** | detección automática | `backend/idiomas.py` (Bloque C) |
| **Idioma de lectura** (por fragmento) | detección por fragmento | `/api/idiomas` → `leerAlto()` |

Cambiar la interfaz a inglés **no** cambia el idioma del documento ni la voz de
lectura: la lectura pide los fragmentos al backend y usa `ca-ES`, `en-US`, etc.
según corresponda. Está verificado en la batería (6.6, 6.7).

## 6. Cómo se añade un idioma nuevo

1. Añadir el código y el nombre a `IDIOMAS` en `i18n.js`.
2. Añadir el código a `IDIOMAS_UI_DISPONIBLES` en `backend/app.py`.
3. Añadir una entrada por clave al final de `T` en
   `despliegue/generar_diccionarios_i18n.py` `(es, ca, en, pt)`.
4. Ejecutar el generador y `aplicar_i18n_html.py` si hay texto estático nuevo.
5. Añadir el `<option>` al selector de Administración.

Con eso quedan cubiertos los puntos 1–3 sin tocar la arquitectura: los cuatro
idiomas futuros que pedía la autorización (Português, Français, Deutsch,
Italiano) solo necesitan el paso 3.

## 7. Estado de las pruebas

- **Batería `pruebas_i18n.py`: 37/37** (existen diccionarios, se sirven por
  HTTP, paridad de claves y orden, sin vacíos, `_t()`, respaldo, marcas del HTML
  apuntando a claves reales, HTML íntegro, sin cadenas visibles sin clave).
- **Verificado en el navegador**: cambio ES→CA→EN sin recargar (título, nav,
  ribbon, paneles), persistencia tras recargar y tras iniciar sesión, selector
  de Administración cambiando el idioma en vivo, diálogos traducidos.
- **Pendiente de prueba física**: iPhone/Safari (protocolo en
  `GUIA-PRUEBAS-MANUALES.md`).

## 8. Limitaciones reales

1. **Cobertura del JS dinámico**: las cadenas traducidas son las visibles de
   los flujos principales; los mensajes de error del backend llegan ya
   traducidos por el servidor y se muestran tal cual. Quedan algunas cadenas de
   bajo registro (tooltips internos, textos de depuración) sin envolver.
2. **El título del documento** (`<title>`) se traduce con `app_titulo`.
3. **Safari/iOS**: no verificada físicamente aquí. `i18n.js` usa APIs estándar
   (`fetch`, `MutationObserver`, `localStorage`) soportadas por Safari 14+.
