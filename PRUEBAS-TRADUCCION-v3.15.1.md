# PRUEBAS-TRADUCCION-v3.15.1.md — Resultados verificables

**Entorno:** local (macOS, Python 3.14 y Python 3.13 con `rapidocr-onnxruntime`),
proveedor LLM **simulado** salvo las pruebas marcadas como reales. Producción no
tocada.

## 1. Batería específica — `backend/pruebas_traduccion.py`

```
Traducción v3.15.1 · 90 comprobaciones, 0 fallos        (Python 3.14)
Traducción v3.15.1 · 100 comprobaciones, 0 fallos       (Python 3.13 + OCR real)
```

| Sección | Comprobaciones | Tipo |
|---|---|---|
| 1. Registro de idiomas (14, grupos, RTL, variantes) | 5 | Unitaria |
| 2. Detección de idioma y variante (14 casos + pt/zh) | 5 | Unitaria |
| 3. Las 110 direcciones modernas | 2 | Unitaria (simulada) |
| 4. Direcciones clásicas (66) | 3 | Unitaria (simulada) |
| 5. Expresiones idiomáticas (A, B, C + honestidad) | 12 | Unitaria (simulada) |
| 6. Instrucciones y glosario llegan al motor | 4 | Unitaria |
| 7. Integridad (párrafos, alfabeto, residuo) | 4 | Unitaria |
| 8. Motor gratuito (pares, truncamiento, degradación) | 6 | Unitaria + red simulada |
| 9. Endpoint asíncrono (en_proceso, caché, 401/400) | 13 | Integración |
| 10. Exportación real (5 formatos + alfabetos) | 8 | Real |
| 11. Compatibilidad Linux/OuiHeberg | 8 | Real (entorno) |
| 12. OCR → traducción → documento profesional | 9 | Real (OCR en 3.13) |
| 12b. Motores recuperados (clásicos, Argos) | 10 | Real (clásicos) + simulado (Argos) |
| 13. Regresión de los demás paneles | 6 | Real |

## 2. Pruebas REALES (clave del servicio, sin simular)

| Prueba | Resultado |
|---|---|
| «¡Choca los cinco!» es→en | **High five!** + 3 alternativas + registro coloquial |
| «toca el dos» ca→en (contexto) | **time to hit the road** + 3 alternativas |
| «El cotxe m'ha fet figa» ca→es | **El coche me ha dejado tirado** + 3 alternativas |
| es→zh | 图书馆里一片寂静。没有人开灯。 (12 CJK, sin avisos) |
| es→ar | تحفظ المخطوطة صمتها… (26 caracteres árabes, RTL) |
| Latín: análisis de 10/10 palabras | lema, categoría, caso y sentido reales |
| Griego: 5/5 palabras (Morpheus) | análisis real del binario recuperado |
| OCR (Python 3.13): imagen de prueba | 131 caracteres reconocidos, 4 líneas, 5,95 s |
| Detección fastText (modelo recuperado) | 11/13 (gl/pt y latín/fr son ambigüedades reales documentadas) |
| Exportaciones reales | DOCX (párrafos), ODT (content.xml válido), PDF (páginas), HTML, TXT |

## 3. Pruebas SIMULADAS (así se marcan)

- Las 110 direcciones y las 66 clásicas: proveedor simulado (comprueba selección,
  troceo, estados, caudal y errores; **no** calidad lingüística).
- Red de MyMemory simulada para truncamiento/troceo/cuota/red (la cuota anónima
  real está agotada; la comprobación real es informativa).
- Argos: disponividad **comprobada**, no simulada (informa `no_operativo` con el
  motivo exacto: falta stanza→torch).

## 4. Regresión del resto de LibraryDS (720 comprobaciones)

| Batería | Resultado |
|---|---|
| `pruebas_traduccion` | 90 ✔ (100 con OCR real) |
| `pruebas_ia_asincrona` | 21 ✔ |
| `pruebas_editorial` | 111 ✔ |
| `pruebas_correccion` | 118 ✔ |
| `pruebas_regresion` | 90 ✔ |
| `pruebas_i18n` | 70 ✔ |
| `pruebas_idiomas` | 34 ✔ |
| `pruebas_aislamiento` | 50 ✔ |
| `pruebas_i18n_backend` | 6 ✔ |
| `pruebas_clave_nvidia` | 24 ✔ |
| `pruebas_free_trial` | 36 ✔ |
| `pruebas_consolidacion` | 70 ✔ |
| `pruebas_literario` | 3 fallos **de la fixture** `/tmp/lds_doc20.txt`, idénticos con el código previo (no regresión) |

## 5. Pruebas de interfaz realizadas en navegador real (antes de perder la conexión)

- Carga de la aplicación, sesión de usuario, versión 3.15.0/3.15.1 visible.
- Estructura del panel: 5 zonas, 14 idiomas de destino + auto, dos grupos
  (modernos/clásicas), 4 motores, árabe marcado RTL.
- Cambio de idioma de interfaz es/ca/en en caliente (incluidos los grupos).
- Análisis Literario (27 marcas) y Editorial (indicadores + checklist con IA).
- Cambio de documento con análisis activo: sin arrastre del documento anterior.
- Borrado de documento con análisis activo: invalidación inmediata.
- Recuperación tras recargar la página (documento y sesión).
- Rutas protegidas sin sesión (401) y `/health`.
- **Pendientes de reanudar** (conexión perdida): tarjetas de expresiones
  rendersizadas, árabe RTL visual, vista móvil, exportación desde la interfaz.
  Estas rutas están cubiertas por la batería y por validación por API.

## 6. Incidencias encontradas y corregidas (evidencia)

1. Dominio `traduccion` ausente en `_IA_ESTADOS` → KeyError 500.
2. `_trabajo(timeout)` con colisión de argumentos.
3. `_trabajo` devolvía dict donde se esperaba `(ia, motivo)`.
4. Truncamiento comprobado contra la red real (cuota agotada).
5. Motor latino: 257 s en 12 palabras → muestra por frecuencia + caché +
   presupuesto de 20 s con declaración de análisis parcial.
6. `pruebas_consolidacion.py` con funciones duplicadas (regresión fantasma).
7. Claves internas (`_fallo_*`) filtrándose al cliente y `motivo` perdido.
8. Frontal: `pendiente` mal inicializado abortaba el sondeo en la primera
   petición.
9. 6 claves i18n ausentes en las opciones nuevas (detectado por `pruebas_i18n`).
10. Etiquetas de grupo de idiomas sin traducir (claves inexistentes).

---

## 7. Pruebas DOM REALES del frontal (jsdom) — `pruebas_frontend/dom_traduccion.js`

Complemento de las pruebas de navegador: carga el **HTML y el script.js reales**
del árbol de pruebas aislado sobre un DOM real (jsdom), con el diccionario i18n
español real, y ejecuta el flujo del frontal de verdad (clic en Cargar, clic en
Traducir, sondeo, pinta el DOM). No es visual: es **funcional sobre el código
real**.

**Resultado: 20 comprobaciones, 0 fallos.**

| Comprobación | Resultado |
|---|---|
| Listas: 14 idiomas + auto, grupos modernos/clásicas, árabe marcado RTL | ✔ |
| Selector de motor con 4 opciones | ✔ |
| Botón Cargar pasa el documento al origen | ✔ |
| Traducción real pintada **con su texto** | ✔ |
| Acciones de exportación visibles | ✔ |
| Tarjeta de expresión con los 11 datos y equivalente natural | ✔ |
| Cabecera con motor y proveedor declarados | ✔ |
| Árabe: RTL en la caja + escritura árabe en el resultado | ✔ |
| Latín: análisis morfológico visible (open_words real) | ✔ |
| Botón PDF → petición real a `/api/exportar` | ✔ |
| Coordinación: un texto nuevo crea un seguimiento nuevo | ✔ |

**Bug real encontrado por esta prueba (y corregido):** el frontal leía
`r.texto_traducido` (nombre del campo en la API antigua) mientras el backend
v3.15.1 devuelve `traduccion` → **el texto traducido no se pintaba nunca**
(la cabecera y las expresiones sí, por eso no se detectaba a simple vista).
Corregido con `tradTexto(r)` que acepta ambos nombres. También se corrigió
`codigoIdioma`, que solo aceptaba nombres y dejaba vacío el campo «Idiomas»
de la tarjeta cuando la respuesta trae códigos.

**Reproducir:**
```
/usr/local/bin/python3 backend/preparar_ui_v3150.py      # árbol aislado
# arrancar el servidor de pruebas (ver el docstring del preparador)
curl -c cj.txt -X POST http://127.0.0.1:5402/api/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"usuario":"uiv3150","contrasena":"UiV3150!x"}'
LDS_COOKIE='lds_sesion=…' node pruebas_frontend/dom_traduccion.js
```

---

## 8. Ampliación v3.15.2 — cadena de motores, arranque y betacode

| Sección nueva | Comprobaciones | Resultado |
|---|---|---|
| 8b · MyMemory `de` (cuota ampliada) | 5 | ✔ |
| 11b · Motor local Argos (ctranslate2) | 8 | ✔ |
| 11c · **Cadena de motores y reservas** | 14 | ✔ |
| 12c · Arranque sin red, betacode y conservación | 9 | ✔ |
| **Total batería v3.15.2** | **131** | **0 fallos** |

Los seis caminos de la cadena verificados: principal operativo → principal;
principal caído → alternativa local con motivo; sin alternativa local → reserva
externa; todo caído → fallo honesto con todos los motivos;motor forzado
inoperativo → fallo honesto; LLM forzado caído → fallo sin degradación
silenciosa. Más: texto largo con truncamiento declarado y conservación de
acentes, signos españoles y saltos de línea.
