# LibraryDS

Banco de trabajo **autoalojado** para escritura, corrección y análisis de
textos. Siete paneles —Documento, Editorial, Literario, Corrección,
Traducciones, IA y Consultas IA— sobre un backend Flask, con análisis **local
primero**: las comprobaciones básicas funcionan sin depender de ningún servicio
externo.

Versión del código en este repositorio: **3.23.4** · Versión en producción: **4.5.0** (prueba controlada, 23/12/2026)

> ## ⚠️ HUECO CRÍTICO DE SINCRONIZACIÓN (26/12/2026)
>
> **Producción está en 4.5.0, pero el código de este repositorio sigue en
> 3.23.4** (`version.txt` = `3.23.4`, último commit de código el 2/12/2026).
> Las versiones 4.1.0–4.5.0 se desplegaron por `scp` directamente a la VPS y
> **su código NO está en GitHub**. Este commit solo actualiza documentación;
> no sube código de producción.
>
> **Si se pierde la VPS, GitHub no tiene la aplicación actual.** Pendiente
> crítico: sincronizar el código 4.x limpio —sin secretos ni datos de
> usuarios— verificando antes el árbol de producción. Hasta entonces,
> `version.txt` se deja en 3.23.4 a propósito: subirlo a 4.5.0 mentiría
> sobre el código que hay aquí. Detalle en [PENDIENTES.md](PENDIENTES.md).


## Qué hace

| | |
|---|---|
| **Documento** | sube y lee `.pdf`, `.docx` e imágenes; extrae texto y medidas |
| **Editorial** | análisis editorial del manuscrito, con informe |
| **Literario** | análisis literario: estructura, personajes, ritmo |
| **Corrección** | corrección ortográfica y gramatical, con sugerencias |
| **Traducciones** | traducción local (Argos) y motores clásicos |
| **IA** | cadena de proveedores de IA configurable desde el panel |
| **Consultas IA** | consultas sobre el documento con contexto |

- **Local primero**: OCR en el servidor (`rapidocr-onnxruntime`), lectura de
  PDF sin binarios del sistema (`pypdfium2`), corrección con `pyspellchecker`.
  Nada de esto sale de tu máquina.
- **Opcional, si lo configuras**: `GROQ_API_KEY` para IA real, LanguageTool si
  detecta un servidor local, y los modelos de Argos para traducción.
- **Usuarios y roles**: `free`, `pro` y `admin`, con almacenes propios,
  autenticación por cookie y panel de administración.
- **Acceso con Google, Apple o Microsoft** (`oauth_externo.py`), opcional.
- **Multiidioma**: castellano, catalán e inglés.

## Producción 4.1.0–4.5.0 (documentado, código aún no en este repo)

Desplegado en producción entre el 22 y el 23/12/2026; ver el detalle y los
límites honestos en [CHANGELOG.md](CHANGELOG.md) y [PENDIENTES.md](PENDIENTES.md):

- **4.1.0 · Verdad de análisis**: corregidos los datos falsos que el análisis
  daba con un epub real; verificado con ese epub y textos sintéticos es/ca/en.
  La exigencia es que funcione con cualquier texto, no solo con un documento.
- **4.2.0–4.3.0 · Escritor que se auto-rellena**: desde el manuscrito se
  proponen personajes, lugares y escenas con la evidencia exacta (cita del
  texto); todo es editable y nada se crea sin aceptación del autor. Libro
  entero con progreso real, universo completo editable.
- **4.3.0 · Asesor de incoherencias**: lista las incoherencias del libro con
  la corrección exacta propuesta; ayuda creativa con diff, nada se inserta
  sin aprobación. Salida editorial (papel/EPUB/portada/prólogo), análisis de
  texto, detector de género.
- **4.4.0 · Semáforo visual, iconos propios y mapa de universo**: verde/
  naranja/rojo **nunca solo color** (icono + etiqueta de texto + forma/borde
  distintos, `aria-label`, contraste medido); iconografía propia de LibraryDS;
  mapa visual del universo editable.
- **4.5.0 · PDF en la interfaz y recomendaciones opt-in**: panel «Editar PDF»
  (operaciones estructurales de páginas; **no** edita el texto dentro de la
  página y lo dice claro) y recomendaciones semanales solo para quien se
  apunta dentro de la app (**opt-in, desactivado por defecto**, baja fácil).

**Sin verificar / conocido flojo** (no se presenta como hecho): la traducción
es→ca **falla en la muestra** probada (error real detectado) y no está
verificada con un libro entero; el ribbon móvil queda cortado a la derecha
(scroll lateral); LanguageTool y el OCR en vivo en producción están sin
verificar.

## Requisitos

- Python 3.10+ y las dependencias de `requirements.txt`
  (Flask, flask-cors, cryptography, pypdf, python-docx, Pillow,
  pyspellchecker, pypdfium2, rapidocr-onnxruntime, certifi).
- Sin Node, sin base de datos externa: el estado vive en ficheros del servidor.

## Arranque

```bash
cd backend
python3 app.py
```

Abre `http://localhost:5002`, crea tu usuario y ya está. La primera vez la
aplicación te da la clave del administrador por la consola.

Para producción: `despliegue/` incluye un addon de Home Assistant (Dockerfile,
`run.sh`, `config.yaml`), una configuración de ejemplo de nginx y scripts de
publicación. Las rutas y los datos de cada servidor los pones tú.

## Estructura

```
backend/        Servidor Flask: app, auth, análisis, corrección, traducción,
                IA, OCR, correo y panel de administración
frontend/       Cliente en JavaScript sin framework, con `vendor/` (pdf.js,
                tesseract, heic), estilos, imágenes, manual e idiomas
despliegue/     Addon de Home Assistant, nginx de ejemplo y scripts
herramientas/   Utilidades de mantenimiento
pruebas_*/      Pruebas y documentos de prueba
```

## Lo que NO va en este repositorio

Por diseño, aquí no se publican los datos de nadie:

- `backend/uploads/` y `backend/uploads.cuarentena/` (documentos subidos)
- `backend/modelos_argos/` (modelos de traducción, se descargan aparte)
- `backend/datos/` (léxicos generados) y `backend/secrets/` (claves)
- `versiones/`, `.backups/` y copias de seguridad antiguas

Todo eso está en el `.gitignore`.

## Licencia

MIT. Consulta [LICENSE](LICENSE).