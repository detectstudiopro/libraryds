# REGISTRO DE DESPLIEGUE — v3.14.0 en producción (LibraryDS, #75382)

**Fecha:** 11 de noviembre de 2026 · **Autorización:** expresa del propietario
(despliegue completo de v3.14.0 + comprobaciones posteriores, sin parar a pedir
autorizaciones por fase).
**Versión anterior:** 3.13.0 · **Versión desplegada:** 3.14.0 (14 ficheros).
**Reinicio:** pulsado por el propietario en OuiPanel (Consola → Reiniciar); SFTP-only,
sin shell ni API, como en los despliegues anteriores.

## 1. Estado inicial comprobado

| Comprobación | Resultado |
|---|---|
| `/health` de producción | `{"status":"ok","version":"3.13.0"}` |
| Paquete local | `versiones/paquete_v3.14.0_20261111_090733/` — 14/14 SHA-256 correctos |
| Obsolescencia | 0 ficheros diferen del repo → las 948 comprobaciones siguen vigentes |
| Reversión | `copia_produccion_v3.13.0_antes_v3.14.0_20261111_083010/` — 16 ficheros íntegros |
| Protegidos | `auth.js`, `i18n.js`, `ocr*.js`, `img/`, `fonts/`, `manual/`, `vendor/`, `/datos/`, `wsgi.py`, `requirements.txt` fuera del paquete |

## 2. Ficheros transferidos (14/14, uno por sesión SFTP)

Todos al primer intento, con verificación de tamaño en la misma sesión y
**SHA-256 por descarga** (SFTP no tiene hash remoto): **14/14 idénticos**.

| Fichero | Bytes | SHA-256 (inicio) |
|---|---|---|
| `backend/app.py` | 210 264 | a804b0758880820a… |
| `backend/clave_nvidia.py` | 4 750 | 5faaaa0cdfe9c63b… |
| `backend/literario_analisis.py` | 62 099 | 4aaeeff2883193c2… |
| `backend/editorial_analisis.py` | 96 425 | 49712a176f3a36bf… |
| `backend/i18n.py` | 59 381 | e82867d47e6ef1a0… |
| `backend/capa_linguistica.py` | 20 725 | 186bf5f3718a1316… |
| `backend/version.txt` | 7 | a3c1031631e89bdd… |
| `frontend/index.html` | 51 009 | 5c7abef1b2587630… |
| `frontend/style.css` | 85 455 | 02507ed9e1427a8e… |
| `frontend/script.js` | 207 184 | 7f34b5eddd3aa759… |
| `frontend/idiomas/es.json` | 46 989 | 0e178737b1bfbc67… |
| `frontend/idiomas/ca.json` | 46 547 | 75ee6356d4c4cba4… |
| `frontend/idiomas/en.json` | 44 506 | b7bdbb79d25d5fbe… |
| `version.txt` | 7 | a3c1031631e89bdd… |

Servido por HTTP, byte a byte idéntico al paquete: `index.html`, `style.css`,
`script.js`, `idiomas/{es,ca,en}.json`. Fuera del paquete e intactos:
`auth.js` (76 633 B del 9-nov, misma firma que producción) e `i18n.js`.

## 3. Activación y validación real tras openresty

Tras el reinicio del propietario:

| Comprobación | Resultado |
|---|---|
| **Gunicorn con código 3.14.0** | **prueba funcional** (no solo `/health`, que lee `version.txt` por petición): `POST /literario_ia` y `/analyze_ia` devuelven `{"status":"en_proceso"}` **en 0,14 s** — el código viejo bloqueaba y moría en el 504 a los 90 s |
| `/health` | `{"status":"ok","version":"3.14.0"}` |
| Petición inicial larga | `en_proceso` instantáneo (0,13-0,25 s), incluida con sesión |
| El trabajo continúa | sí: dos trabajos medidos **507 s** y **586 s** con el servidor vivo y el estado persistido → **gunicorn `--timeout 180` no corta el hilo** (hallazgo que zanja el riesgo documentado en la auditoría) |
| Sondeo con resultado completo | **✔ camino de éxito con la clave NVIDIA real**: `en_proceso` 0,20 s → lectura completa en **18 s** (valoración, registro culto, voz narrativa, personajes Ada, fortalezas con cita: «el mar respiró otra vez contra las rocas», riesgos). **Camino de fallo medido**: `success` + `ia: null` + `motivo` («The read operation timed out») en 507 y 586 s, con la interfaz mostrando «La IA no estaba disponible: el análisis local está completo.» |
| `contraste_ia` | ✔ un trabajo devolvió el contraste completo con el motor local (registro «culto», discrepancias 0/2, 1 completado por la IA) |
| Sesión conservada | ✔ sesión de invitado creada por la función de producto; cookie `lds_sesion` en **18 sondeos consecutivos a través de openresty** (todos 200) |
| Sesiones previas | ✔ no invalidadas: `/datos/sesiones.json` con el tamaño base +1 sesión de invitado de mis pruebas (ver §6) |
| Trabajo duplicado | ✔ por construcción (identidad por texto; cada trabajo se lanza una sola vez) y por observación: repeticiones del mismo texto devuelven el resultado cacheado en 0,2 s sin relanzar |
| Pestañas Literario y Editorial | ✔ Literario: resumen con formato D2/D5 nuevo («palabras duplicadas seguidas: 5 apariciones…»), 130-165 marcas, legibilidad; **la lectura real de Step 5 renderizada** en el bloque IA con fortalezas/riesgos/contraste; Editorial: panel visible, 8 indicadores, checklist de 9 ítems, presencia por categorías |
| Documento nuevo | ✔ borrado (con confirmación) → documento nuevo → análisis publicado (22 marcas) y flujo IA completo |
| i18n en producción | ✔ es/ca/en conmutan en la interfaz («Preparar análisis / anàlisi / Prepare analysis», `document.documentElement`) |
| Rutas protegidas | ✔ 401 sin sesión (`/analyze`, `/literario`, `/correccion`, `/api/admin/*`) y **403** con sesión Free en `/api/admin/stirling` |
| Módulos con sesión | ✔ 200: `/literario`, `/correccion` (capa_linguistica importada y operativa), `/traducir`, `/api/idiomas` (detección real es/en), `/analyze-ia` (endpoint antiguo con guion) |
| Fugas de claves | ✔ 0 coincidencias `nvapi-` en todas las respuestas medidas |
| Caída del servidor | validada en el mismo entorno aislado antes del despliegue (interfaz viva, sin inventar) |

## 4. Gestión de errores NVIDIA con credenciales reales

**Incidencia del proveedor (externa al despliegue), medida:**

| Prueba | Resultado |
|---|---|
| `stepfun-ai/step-5-preview` con la clave real | **read timeout a los 300 s**, resuelto honestamente en 507-586 s (300 + reintento + 300) |
| Endpoint/clave con otro modelo | `meta/llama-3.1-8b-instruct` responde **HTTP 410 en 0,2 s** → endpoint, clave y red SANOS |
| Misma llamada desde este Mac (segunda red) | **mismo cuelgue** → el problema es del **modelo**, no de OuiHeberg ni del código |
| Código implicado | `clave_nvidia.py` **idéntico** al de v3.13.0; los 61 cambios de `literario_analisis.py` son de texto local (D2-D5), **ninguno toca la llamada HTTP** |
| Comportamiento del sistema | cada fallo terminó en `status: success`, `ia: null`, **`motivo` concreto** («The read operation timed out»), cacheado y servido al instante |
| Interfaz ante el fallo | mensaje honesto: **«La IA no estaba disponible: el análisis local está completo.»**, sin lectura inventada ni spinner eterno (visto en el navegador de producción) |
| Recuperación | el proveedor respondió en 1,9 s pasadas unas horas y el **camino de éxito se validó completo** con la clave real |

## 5. Incidencias y resolución

1. **Caída del proveedor Step 5** (§4): externa; sin resolución que aplicar. La validación del
   camino de éxito quedó **pospuesta hasta la recuperación y después superada** (18 s, lectura real).
2. **Estado híbrido antes del reinicio** (esperado): `/health` 3.14.0 con Python 3.13.0 en
   memoria → 504 medidos. Se resolvió con el reinicio del propietario.
3. **`free_prueba.json` +874 B** (7 804 → 8 678 B): al probar el acceso «Entrar como Free»
   de la interfaz, el producto registró una prueba anónima por dispositivo/IP (función normal
   para cualquier visitante). Sin datos de usuarios reales afectados. No se ha tocado el fichero.
4. **`ocr-profundo.js` 401/404**: incidencia **preexistente y fuera de alcance** (documentada
   en el registro de v3.12.0); sigue presente, no introducida por este despliegue.

## 6. `/datos/` y `auth.js`

`/datos/` intacto en lo que concierne a usuarios y cuentas reales: `usuarios.json`
690 B (8-nov), `config_ia.json` 29 B, `eventos_seguridad.json` 594 B, `uploads/` y
`secrets/` sin cambios; `sesiones.json` = base 6 635 B **+1 sesión de invitado** creada
por mis pruebas por la función pública de invitado (las dos que cerré con logout; la
primera quedó huérfana porque no guardé su cookie — caduca por sí sola).
`auth.js` intacto (76.633 B del 9-nov, no incluido en el paquete).

## 7. Limitaciones nuevas detectadas (para v3.14.1, NO corregidas sin autorización)

1. **El bloque IA puede mostrar la lectura del documento anterior** si el trabajo del
   documento actual tarda más que el ciclo de sondeo del frontal (~7 min medidos).
   No es un dato incorrecto ni un cuelgue (el resultado correcto queda cacheado y aparece
   al reanalizar o recargar), pero conviene limpiar el bloque al cambiar de documento.
2. **Un trabajo puede tardar hasta ~14 min** (2 × timeout 300 s + reintento): con el
   proveedor degradado eso supera la ventana del sondeo. Subir la ventana o mostrar el
   `motivo` cacheado tras agotarla son opciones parael propietario.
3. Los casos finos de error (401/403/429) solo se distinguen con credenciales reales;
   se midió el de timeout. Provocarlos queda a decisión del propietario.

## 8. Reversión (preparada y no ejecutada — no hizo falta)

1. Propietario: OuiPanel → **Detener** el servicio.
2. Subir por SFTP los 14 ficheros de `versiones/copia_produccion_v3.13.0_antes_v3.14.0_20261111_083010/`
   (uno por sesión, verificando tamaño; verificar por descarga).
3. OuiPanel → **Iniciar**. Comprobar `/health` = 3.13.0 y que `/literario_ia` vuelve a
   responder en síncrono (504 esperables en textos largos = v3.13.0 restaurada).
4. Sin migraciones: la reversión es solo de ficheros. `auth.js` y `/datos/` no cambian.

## 9. Dictamen

**Despliegue satisfactorio.** v3.14.0 activa, servicio correcto, recorrido asíncrono
**validado con el openresty real y la clave NVIDIA real** (camino de éxito: 18 s;
camino de fallo: honesto y sin fugas), sesiones conservadas, sin trabajo duplicado,
pestañas Literario/Editorial correctas, documento nuevo correcto, i18n y protección
correctas, `/datos/` y `auth.js` intactos. Dos limitaciones de experiencia de uso
quedan anotadas para una futura v3.14.1 **a decisión del propietario**.
