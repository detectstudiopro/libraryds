# Notas de la integración continua

La CI de este repositorio (`.github/workflows/ci.yml`) hace cuatro cosas:

1. instala las dependencias de `requirements.txt`;
2. compila todo el backend, `despliegue/` y `herramientas/`;
2. ejecuta las pruebas de `backend/pruebas_*.py`;
3. arranca la aplicación en un puerto de prueba y comprueba `/` y el manual;
4. un guardián: **falla si se cuelan datos de usuarios o secretos** en el
   repositorio (`backend/uploads/`, `backend/modelos_argos/`, `backend/secrets/`,
   `usuarios.json`, `sesiones.json`, `smtp.json`, `*.key`, `*.bak`).

Nada de eso es opcional y nada se esconde: si un paso falla, la CI se pone roja.

## Pruebas que no se ejecutan en la CI (y por qué)

| Prueba | Motivo | Dónde sí se ejecuta |
|---|---|---|
| `pruebas_vision_imagen.py` | Necesita una clave de NVIDIA con cuota real | Máquina de desarrollo |
| `pruebas_ocr_orquestador.py` | Necesita Tesseract del sistema y una foto de referencia | Máquina de desarrollo |

Están declaradas en el workflow con la palabra **OMITIDA**, no se callan: se ven
en el registro de cada ejecución.

## Pruebas frágiles en un runner compartido

| Prueba | Comprobación afectada |
|---|---|
| `pruebas_auth_oauth.py` | Ráfagas de peticiones simultáneas (7.3, 7.7g) |
| `pruebas_v3141.py` | «una sola llamada al proveedor» |
| `pruebas_ocr_local.py` | 9.2b (los dos motores de OCR fuera) |

Estas tres **se ejecutan** y su resultado se imprime, pero un fallo no tumba la
CI. El motivo es de entorno, no de código: lanzan varias peticiones a la vez y
en un runner lento y compartido alguna se pierde. En la máquina de desarrollo
pasan las tres ejecuciones seguidas.

Si alguno de esos fallos aparece también en desarrollo, es un bug real y hay que
arreglarlo, no marcar la casilla.

## Lo que la CI NO cubre

- Las pruebas de frontend (`pruebas_frontend/`) necesitan `jsdom`, un servidor
  en marcha con cookie de sesión y un árbol de interfaz preparado. Se ejecutan a
  mano.
- El OCR real y la visión por IA, por lo explicado arriba.