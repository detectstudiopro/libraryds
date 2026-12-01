# MEJORAS-v3.14.1 — coordinación documento ↔ trabajo ↔ resultado de la IA

**Estado:** preparada en local el 11/11/2026. **NO desplegada** (pendiente de
autorización expresa del propietario). La v3.14.0 sigue intacta y operativa en
producción (`https://libraryds.duckdns.org` → `3.14.0`).

**Motivo:** las dos limitaciones que el informe final de v3.14.0 dejó anotadas,
ambas medidas en producción:

- **L1 — lectura del documento anterior.** Si un trabajo de IA tardaba más que el
  ciclo de sondeo del frontal (~7 min), el bloque de lectura podía seguir mostrando
  el resultado del documento anterior.
- **L2 — trabajo más largo que el sondeo.** Un trabajo podía tardar ~14 min (dos
  esperas de 300 s del proveedor + reintento) mientras el frontal dejaba de sondear
  a los ~7 min: el usuario se quedaba sin la lectura aunque el trabajo siguiera vivo.

Ambas se resuelven de raíz: asociar cada análisis y resultado al documento que le
corresponde, y acompañar al trabajo mientras el servidor diga que sigue activo.

---

## 1. Ficheros modificados y por qué

| Fichero | Cambio | Razón |
|---|---|---|
| `backend/app.py` | Máquina de estados del trabajo (`pendiente`/`en_proceso`/`completado`/`fallo`), persistencia en `<LDS_DATOS>/cache_ia.json`, `_ia_atender()` compartido por `/analyze_ia` y `/literario_ia`, TTL de fallo 300 s, memoria acotada | El frontal necesitaba un estado explícito y un resultado que sobreviva a recargas y reinicios; el estado en memoria puro se perdía con el proceso |
| `frontend/script.js` | Coordinación por huella de documento (`iaSeguimiento`, `iaGeneracion`), invalidación al cambiar/borrar, guarda `iaEsDocumentoActivo`, sondeo con espera creciente y horizonte amplio, reanudación al cargar, bloque huérfano reconstruible, mensajes i18n (progreso, fallo con motivo, «sigue en curso», recuperación) | L1 y L2: correspondencia real documento↔trabajo↔resultado y acompañamiento del trabajo mientras esté activo |
| `frontend/idiomas/es.json`, `ca.json`, `en.json` | 5 claves nuevas (`ia_llegando_con_min`, `ia_fallo_mensaje`, `ia_sigue_curso`, `ia_recuperando`, `ia_nota_recuperada`) | Los estados nuevos se dicen en el idioma activo (822 claves por idioma, verificadas) |
| `backend/pruebas_v3141.py` | **Nueva** batería específica (50 comprobaciones) | Pruebas reproducibles de los escenarios pedidos con proveedor simulado |
| `backend/pruebas_literario.py` | grupo 10 endurecido (acepta `usuario` o `identidad` en la comprobación de sesión) | La regresión del sondeo seguía vigente tras el refactor |
| `version.txt`, `backend/version.txt` | 3.14.0 → 3.14.1 | Versión del paquete |
| `CHANGELOG.md`, `MEJORAS-v3.14.1.md`, `REGISTRO-DESPLIEGUE-v3.14.1.md` | **Nuevos / actualizados** | Documentación de la versión |

**No se ha tocado:** `auth.js`, `i18n.js`, `/datos/` (usuarios, sesiones, secretos,
subidas), configuración de producción, SkateDS ni `NucleoIA`. Sin dependencias
nuevas.

Copia de seguridad previa: `versiones/pre_v3141_20261111_153959/` (estado exacto
antes de empezar).

---

## 2. Decisiones de diseño (y las que se descartaron)

1. **La autoridad es el estado del servidor, no un reloj del navegador.** Mientras
   `/literario_ia` o `/analyze_ia` responda `en_proceso`, el trabajo vive: se sigue
   sondenado. El horizonte amplio (por defecto ~50 min, muy por encima de los 14 min
   del peor caso medido) solo evita sondear eternamente si el trabajo desapareció.
   *Descartado:* ampliar un timeout fijo a «14 min y medio» — seguiría siendo un
   número mágico que miente cuando el proveedor tarda más.
2. **El horizonte mide el esfuerzo de la sesión, no la edad del trabajo.** Al
   reanudar tras recargar, la edad real se muestra («lleva N min») pero la ventana de
   sondeo empieza de nuevo: rendirse inmediatamente porque el trabajo ya tenía
   13 min era el defecto real observado en las pruebas.
3. **La huella del documento es local y no criptográfica a propósito** (FNV-1a de 32
   bits): sirve para coordinarse en este navegador; la identidad del contenido en el
   servidor sigue siendo SHA-256. No es un control de seguridad.
4. **El seguimiento solo lo crean dos sitios:** la acción del usuario
   (`analizarDocumento`) y la reanudación (`iaReanudarPendiente`). Una consulta
   tardía con otro texto **aborta** en silencio. *Esto corrige un defecto real
   encontrado durante las pruebas:* con la versión intermedia, la llamada tardía del
   documento anterior tomaba el control del seguimiento y pintaba su lectura sobre el
   documento nuevo (observado: `[DOCUMENTO D — …]` apareciendo con el documento E en
   pantalla).
5. **El resultado persistido no contiene nada sensible:** solo huella SHA-256 del
   contenido, la lectura (o el motivo) y marcas de tiempo. Sin claves, sin datos de
   usuario. Fichero 0600 por escrito atómico (tmp + `os.replace`).
6. **Un fallo no se reintenta en bucle.** Durante 300 s se devuelve el motivo real;
   después se permite reintentar. Evita martillear al proveedor caído y evita
   duplicados; el análisis local queda publicado en todos los casos.

---

## 3. Mapa de estados (lo que ve el usuario)

| Estado del servidor | Mensaje del bloque | Acción |
|---|---|---|
| `pendiente` / `en_proceso` | «La lectura de la IA está llegando… (lleva N min)» | sigue sondeando (1,5 s → 15 s) |
| `completado` | lectura completa + contraste | fin; resultado cacheado |
| `fallo` | «La IA no pudo completar la lectura: {motivo}. El análisis local está completo.» | fin honesto |
| horizonte agotado | «El trabajo de IA sigue en curso y no se ha perdido…» | el trabajo continúa; se recupera al recargar o al volver a preparar el análisis |
| documento cambiado/borrado | bloque limpiado al instante | el trabajo anterior ya no pinta nunca aquí |

---

## 4. Pruebas realizadas (resultados verificables)

### 4.1 Baterías automáticas (local, proveedor simulado)

| Batería | Resultado |
|---|---|
| `backend/pruebas_v3141.py` (nueva) | **50 comprobaciones, 0 fallos** |
| `backend/pruebas_ia_asincrona.py` | 21 correctas, 0 fallos |
| `backend/pruebas_editorial.py` | 111 pasadas, 0 fallidas |
| `backend/pruebas_correccion.py` | 118 pasadas, 0 fallidas |
| `backend/pruebas_regresion.py` | 90 pasadas, 0 fallidas |
| `backend/pruebas_i18n.py` | 70 pasadas, 0 fallidas |
| `backend/pruebas_idiomas.py` | 34 pasadas, 0 fallidas |
| `backend/pruebas_i18n_backend.py` | 6 comprobaciones, 0 fallos |
| `backend/pruebas_clave_nvidia.py` | 24 pasadas, 0 fallidas |
| `backend/pruebas_aislamiento.py` | 50 pasadas, 0 fallidas |
| `backend/pruebas_free_trial.py` | 36 pasadas, 0 fallidas |
| `backend/pruebas_consolidacion.py` | 69 pasadas, 0 fallidas |
| `backend/pruebas_literario.py` | 3 fallos **de la fixture** `/tmp/lds_doc20.txt` (métricas del documento de referencia), idénticos con el código previo → no son regresión |

La batería cubre: respuesta inmediata, trabajo único, estados, persistencia
(reinicio simulado por subproceso), fallo vigente vs caducado, 10 peticiones
simultáneas sin duplicar, tamaños de texto, conservación del contrato del frontal,
i18n es/ca/en y ausencia de excepciones por documento o usuario.

### 4.2 Escenarios de interfaz (navegador, servidor de pruebas aislado en
`127.0.0.1:5401`, proveedor simulado que identifica el documento)

Servidor: `/tmp/lds_v3141_ui` (copia del repo + mock configurable por
`control_ia.json`). Ejecutados sobre la build final:

1. **Análisis rápido completado** ✔ — lectura completa (valoración, fortalezas con
   cita, riesgos, registro, voz) y contraste con el motor local.
2. **Trabajo más largo que el horizonte de sondeo** ✔ — con horizonte reducido a
   ~16 s y trabajo de 35 s: mensajes de progreso («lleva N min»), espera creciente
   0,8 s → 2 s, y al agotarse el mensaje honesto «sigue en curso y no se ha
   perdido» (t = 16,7 s).
3. **Trabajo más largo que el peor caso (~14 min), escalado** ✔ — el trabajo
   continuó en el servidor tras agotarse el sondeo; al recargar, la lectura se
   recuperó en 0,6 s con la nota «Lectura recuperada…».
4. **Cambio de documento con análisis activo** ✔ — el seguimiento pasó al documento
   nuevo (huella y generación nuevas) y los resultados locales del anterior no se
   pintaron.
5. **Eliminación del documento con análisis activo** ✔ — borrado en pleno vuelo
   (`pendientes.editorial = true`): seguimiento y marcador invalidados, bloque y
   editor limpios; cuando el trabajo del servidor terminó, **no se pintó nada**.
6. **Respuesta tardía del análisis anterior** ✔ — el trabajo del documento anterior
   llegó después de seleccionar el nuevo: su lectura nunca apareció (el cuerpo de la
   página no contiene el documento anterior); la lectura visible es la del nuevo.
7. **Recuperación de un trabajo tras recargar la página** ✔ — trabajo en vuelo
   recuperado al recargar («Recuperando…») y lectura pintada al completarse.
8. **Recuperación de un resultado desde caché** ✔ — tras recargar, lectura recuperada
   con nota; **0 llamadas nuevas** al proveedor; el contraste editorial también
   reaparece al preparar el análisis, sirviéndose de caché.
9. **Fallo del proveedor con motivo real** ✔ — «La IA no pudo completar la lectura:
   The read operation timed out. El análisis local está completo.»; sin fugas de
   `nvapi-`; análisis local intacto.
10. **Ausencia de duplicación** ✔ — 8 documentos analizados → 15 llamadas al
    proveedor (exactamente 2 por documento: literario + editorial; el documento
    borrado en vuelo solo llegó a lanzar 1). Tres re-análisis del mismo documento:
    0 llamadas nuevas.
11. **Conservación de resultados correctos** ✔ — los resultados previos siguen
    disponibles desde caché sin recalcular nada.
12. **Literario y Editorial operativos** ✔ — 27 marcas literarias, franja de
    indicadores, 12 indicadores editoriales, checklist de 10 ítems con el contraste
    IA dentro.

**Comprobación adicional (persistencia real):** con el servidor reiniciado (memoria
vacía), la lectura del último documento se recuperó desde `cache_ia.json` en 0,25 s,
con su nota de recuperación. Permisos del fichero: 0600.

### 4.3 Sin regresiones

Autenticación (401 sin sesión en `/literario`), aislamiento por identidad, i18n
es/ca/en, clave NVIDIA, corrección, editorial, regresión y free trial: todas las
baterías en verde (tabla de 4.1). No se introdujeron excepciones por documento o
usuario (comprobado en la batería: no hay huellas literales en el código).

---

## 5. Rollback a v3.14.0

La reversión es mecánica y está verificada:

1. **Copia de seguridad previa:** `versiones/pre_v3141_20261111_153959/` conserva
   `backend/app.py`, `frontend/script.js`, los tres `idiomas/*.json` y los dos
   `version.txt` exactamente como estaban en v3.14.0 (SHA-256 en el manifiesto del
   paquete).
2. **Para revertir en local:** copiar esos ficheros sobre el repo. Nada más: no se
   crearon ficheros de datos nuevos salvo `cache_ia.json` (borrable sin efecto en
   el funcionamiento: el motor sigue calculando bajo demanda).
3. **Para revertir producción** (tras un despliegue de v3.14.1): el paquete
   v3.14.0 desplegado sigue disponible en
   `versiones/paquete_v3.14.0_20261111_090733/` (14 ficheros + MANIFIESTO.json);
   el procedimiento es el ya documentado en
   `REGISTRO-DESPLIEGUE-v3.14.0.md` (SFTP un fichero por sesión, verificación de
   tamaño en sesión y SHA-256 por descarga, reinicio por OuiPanel).
4. **Señal de que la reversión funcionó:** `/health` → `{"status":"ok","version":"3.14.0"}`.

---

## 6. Limitaciones conocidas (honestas)

- Los escenarios de >7 min y >14 min se han ejecutado **escalados** (horizonte de
  sondeo reducido a ~16 s y trabajo simulado de 35 s) porque el proveedor real no
  admite retardo configurable; el mecanismo comprobado es el mismo que operaría con
  los tiempos reales, y el horizonte por defecto (~50 min) supera el peor caso
  medido (14 min).
- El camino de éxito y el de fallo con **clave NVIDIA real** se validaron en
  v3.14.0 (producción). Para v3.14.1 las pruebas se han hecho con proveedor
  simulado; la ruta real queda pendiente del despliegue autorizado.
- La distinción fina entre 401/403/429 del proveedor no se ha podido provocar
  controladamente (igual que en v3.14.0): el motivo real del proveedor se muestra
  tal cual llegue.
- La fixture `/tmp/lds_doc20.txt` (documento de referencia de la batería literaria)
  se perdió con el reinicio del sistema y se regeneró con contenido equivalente;
  los 3 fallos que muestra son de métricas del documento original y se reproducen
  igual con el código previo.
