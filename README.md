# LibraryDS

Banco de trabajo **autoalojado** para escritura, corrección y análisis de
textos. Siete paneles —Documento, Editorial, Literario, Corrección,
Traducciones, IA y Consultas IA— sobre un backend Flask, con análisis **local
primero**: las comprobaciones básicas funcionan sin depender de ningún servicio
externo.

Versión actual: **3.23.4**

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