# Notas CI — LibraryDS

Workflow: `.github/workflows/ci.yml` («Suite, arranque y guardián de datos»),
en cada push a `main`. La app de GitHub de Muse no tiene permiso de
escritura sobre workflows (403 al intentarlo el 26/12/2026): el workflow
solo lo puede tocar Albert o una sesión con ese permiso.

## Qué pasó el 26/12/2026

La sincronización del código 4.5.0 se hizo en 12 commits y cada uno disparó
la CI: 12 correos de fallo. La suite llevaba rota desde antes de la
sincronización (el repo estaba en 3.23.4 y nadie la corría contra 4.x):
tests desactualizados respecto a cambios reales de la app, no una regresión
de la sincronización. Corrección en un solo push, verificada en local
(Python 3.12, dependencias de `requirements.txt`) antes de subir.

Fallos encontrados y arreglo:

1. `pruebas_editorial.py`, `pruebas_ia_asincrona.py`,
   `pruebas_clave_nvidia.py`: llamaban a `/analyze_ia` y `/literario_ia`
   sin sesión; desde v4.0.3 exigen sesión (antes cualquiera gastaba la
   cuota de IA). Ahora entran con un usuario de prueba. La ruta del Mac
   del autor (`/Users/albertruiz/...`) en `pruebas_ia_asincrona.py` se
   sustituyó por la ruta del propio fichero y datos temporales.
2. `pruebas_i18n.py`: comparaba las banderas contra los originales en el
   Mac del autor. Ahora compara la huella SHA-256 de los originales.
3. `pruebas_consolidacion.py` (contenido triplicado en el fichero; manda
   la última definición): B7 solo simulaba la ausencia de `pypdf`, pero
   el motor principal es `pypdfium2`; C11 esperaba que una URL inválida
   quedara guardada, cuando `fijar_config` la rechaza sin guardarla; D6
   esperaba el par de sustitución RTF sin el `?` de reserva tras cada
   `\u`, que es lo correcto. Además, un PDF sin páginas daba el mensaje
   genérico de «corrupto»: `backend/app.py` ahora dice «no tiene
   páginas» cuando un motor abre el PDF y cuenta cero páginas.
4. `pruebas_auditoria_v2515.py`: la definición de escena ya no dice
   «párrafo» (escena = categoría principal); el test comprueba la
   definición vigente.
5. `pruebas_novedades.py`: el regex de la cabecera fija se quedó corto
   con el comentario y el icono nuevos. `pruebas_v270.py`: el progreso
   ahora se llama con clave i18n (`progreso(_t(...))`).
6. `pruebas_servicios_externos.py`: el grupo 7 llamaba al generador real
   (Pollinations). Ahora se simula, como el resto de la batería.
7. `pruebas_traduccion.py`: en CI no hay Georgia y la fuente por defecto
   de PIL era minúscula; el OCR no reconocía un texto detectable. Fuente
   por defecto a tamaño 34.
8. `pruebas_paddle_ocr_servidor.py`: no es una prueba, es una evaluación
   manual que crea un venv e instala PaddleOCR. En CI se declara omitida
   (variable `CI`), igual que visión y OCR orquestador en el workflow.
9. `pruebas_admin_ia.py`: los mocks usaban id de clave `"k1"` y la ruta
   DELETE es `<int:id_clave>`. Ids numéricos en los mocks.
10. `pruebas_clave_nvidia.py`: el caso «fichero sin permisos» no bloquea
    como root (local); en CI no es root. Se acepta solo si euid es 0.

## Omitidas y frágiles (declaradas en el workflow)

- Omitidas: `pruebas_vision_imagen.py` (clave NVIDIA real),
  `pruebas_ocr_orquestador.py` (Tesseract + foto del autor),
  `pruebas_paddle_ocr_servidor.py` (evaluación manual, ver arriba).
- Frágiles (se ejecutan, no tumban la CI): `pruebas_auth_oauth.py`,
  `pruebas_v3141.py`, `pruebas_ocr_local.py` — concurrencia/tiempo en
  runner compartido.

## Guardián de datos

Sin cambios: sigue fallando si entra `backend/uploads*`,
`backend/modelos_argos/`, `backend/secrets/`, `usuarios.json`,
`sesiones.json`, `smtp.json`, `*.key` o `*.bak`.

Nota: `backend/clave_nvidia.py` SÍ está en el repo (versionado desde
antes; es el cargador, lee la clave de `secrets/`/entorno y no contiene
ninguna). La entrada de sincronización del CHANGELOG decía que quedó
excluido: lo excluido fue no volver a subirlo, no borrarlo.

## 26/12/2026 (nit) — CI de 1 h 26 min por push

Los runs de los push 4.5.1–4.5.6 tardaban ~1 h 26 min y fallaban:
un correo por run. Causa: el reintento en frío de LanguageTool
introducido en 4.5.3 dormía 10 s en cada `revisar()` si el servicio
no respondía; en producción responde, en CI no existe, y la suite
hace cientos de revisiones. Arreglo: la espera/reintento solo se
paga si la última sonda tiene más de 300 s; la sonda normal sigue
cada 60 s. La suite local completa pasa a ~9 min (con PaddleOCR,
que en CI se omite) y solo fallan las frágiles declaradas
(`pruebas_auth_oauth.py`, `pruebas_ocr_local.py`,
`pruebas_v3141.py`, esta última por tiempo). Regresiones sin
LanguageTool destapadas y arregladas en el mismo push: ver
CHANGELOG. No se pudieron cancelar los runs antiguos en cola:
la API de Actions sin token da 403/rate-limit y el conector de
GitHub no expone Actions; cada run viejo que termine enviará su
correo. Para que no se repita: `concurrency` con
`cancel-in-progress` en el workflow (solo Albert puede tocarlo)
y no hacer varios push seguidos sin esperar la CI del primero.
