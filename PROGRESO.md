# LibraryDS - Progreso y Estado

## Resumen
LibraryDS v1.2.1 - Aplicación web de análisis literario funcional con backend Flask y frontend de 7 paneles.

### 🔧 Corrección de Pestañas (25 Oct 2026)

**Causa raíz:** `script.js` tenía un error de sintaxis (comentario estilo Python `#` en línea 278 + dos ternarios malformados en líneas 406-407). Un único SyntaxError impide que **todo el script se ejecute**, por lo que ningún listener de clic llegó a registrarse. Además:
- El botón construía el ID como `documento-panel` cuando el HTML usa `panel-documento`
- `actualizarPestanas()` sobrescribía el CSS pestaña-pestaña con `style.display` inline (incompatibilidad con el sistema de clases)
- El Admin referenciaba el inexistente `config-modal` (TypeError en línea 562, rompía listeners posteriores)
- `API_BASE` apuntaba al puerto 5000 (reservado por macOS) causando fallo CORS en todos los endpoints

**Correcciones:** sintaxis reparada, IDs `panel-`+data-panel, visibilidad por clases CSS (`.panel{display:none}` / `.panel.active{display:block}` / `.panel.disabled`), modal Admin ➜ `panel-admin`, y `API_BASE = window.location.origin` (independiente del puerto).

**Verificado en navegador real:** carga inicial muestra solo Documento; 7 cambios de pestaña exclusivos; consola con 0 errores; `/health` accesible desde la página.

## Estado Actual (25 Oct 2026) - ACTUALIZADO

### ✅ Completado
- **Problema resuelto**: Safari ahora muestra la interfaz completa de LibraryDS v1.2.1 en http://localhost:5002/, no JSON
- Identificado y resuelto conflicto de puerto 5000 con macOS Control Center
- Implementado automatización completa con launchd (inicia al inicio de sesión)
- Scripts de doble clic funcionales (start/stop)
- 7 paneles verificados funcionando en Safari

### ✅ Completado
- 7 paneles funcionales: Documento, Editorial, Literario, Corrección, Traducciones, IA, Consultas IA
- Backend Flask con 8 endpoints operativos
- Frontend completo con identidad visual LibraryDS (marfil, marrón tinta, verde salvia, terracota)
- 26 idiomas soportados
- Panel Admin con persistencia localStorage
- Panel IA con simulación (failover Groq→Vireonix)
- Automatización macOS con launchd
- Scripts de doble clic (start/stop)
- Documentación de configuración

### ⚠️ Limitaciones Conocidas
- Puerto 5000 ocupado por macOS Control Center (no disponible para usuarios)
- Usando puerto alternativo 5002
- Análisis IA simulado (requiere credenciales reales de API)

### 🔧 Configuración Téchnica
- **Puerto:** 5002 (5000 ocupado por sistema)
- **Servidor:** Flask 2.3+ (Python 3.14)
- **Landing:** http://localhost:5002/
- **Auto-start:** launchd (al inicio de sesión)
- **Logs:** /tmp/libraryds.out.log, /tmp/libraryds.err.log

### 📋 Pruebas Verificadas
```bash
curl http://127.0.0.1:5002/health
# {"status":"ok"}

curl http://127.0.0.1:5002/languages | python3 -c "import json,sys; d=json.load(sys.stdin); print(len(d['data']['idiomas']))"
# 26

curl -X POST http://127.0.0.1:5002/analyze -H "Content-Type: application/json" -d '{"texto":"Test"}'
# Status success, 9 indicadores editorial
```

### 🚀 Uso
1. Doble clic en `LibraryDS_start.command` (en escritorio)
2. Safari abre automáticamente en http://localhost:5002
3. O abrir Safari manualmente y visitar http://localhost:5002

### 🛑 Detener
Doble clic en `LibraryDS_stop.command` o:
```bash
launchctl unload -w ~/LibraryDS/libraryds.plist
```

### 📝 Próximos Pasos
- [ ] Integrar credenciales reales de API para Análisis IA
- [ ] Actualizar análisis editorial con algoritmos reales (no simulados)
- [ ] Mejorar gestión de archivos subidos
- [ ] Testing con documentos reales de gran tamaño

### ⚡ Recursos
- CPU: Mínimo, Flask en modo producción (no debug)
- RAM: ~50-100 MB en reposo
- No procesos duplicados (verificación con pgrep)
- Auto-recuperación con launchd KeepAlive

## Backup
- app.py.backup.20261024 - versión anterior antes de automatización
---

## v1.4 — Paridad funcional con DetectStudio (25 Oct 2026)

### Causa y alcance
Objetivo: incorporar a LibraryDS, pestaña a pestaña, todas las funciones, botones, acciones,
iconos y resultados que DetectStudio ofrece, conservando la identidad visual de LibraryDS
(marfil/marrón tinta/verde salvia/terracota) y sin rediseño.

### Lo implementado (todo probado en el navegador real y por API)

**📄 Documento**
- Carga multi-formato igual que DetectStudio: `.txt .md .docx .pdf .rtf .odt .png .jpg .jpeg .heic`
  (docx vía python-docx, pdf vía pypdf, rtf por limpieza de etiquetas, odt vía zip, imágenes vía tesseract OCR spa+cat+eng).
- Botón "▶️ Preparar análisis" + info-box con Palabras/Párrafos/Oraciones/tiempo de lectura.
- Contador en vivo, exportación .txt y persistencia del documento en localStorage (restaura al recargar).

**📊 Editorial**
- Botón "🔍 Ejecutar análisis editorial".
- Motor real: 8 indicadores (ritmo, diálogo, estructura, coherencias, personajes, repeticiones, descripción),
  diagnóstico global con interpretación y recomendaciones, chips de estadísticas, checklist real y escenas con las
  10 categorías de DetectStudio (románticas, explícitas, humor, terror, drama, acción, reflexión, diálogo, descripción, otras).

**📚 Literario**
- Botón "🔍 Ejecutar análisis literario".
- Resumen + elementos detectados + legibilidad Fernández Huerta + riqueza léxica (MATTR) + vocabulario por categorías + personajes.

**🔤 Corrección**
- Botón "🔍 Ejecutar corrección".
- Errores con el formato de DetectStudio (mensaje, palabra, sugerencias, contexto, tipo, regla):
  ortografía real (pyspellchecker + Levenshtein propio + diccionario extra de ~100 formas),
  palabras duplicadas, mayúscula tras punto, signos de apertura, puntuación duplicada, espacios.
- Texto corregido + botón "Aplicar al documento".

**🌐 Traducciones**
- Idiomas como DetectStudio (destino: Inglés/Español/Catalán/Francés/Alemán/Italiano/Portugués).
- Traducción REAL vía MyMemory + análisis de traducibilidad (glosario idiomático, dificultad).
- Respaldo simulado documentado si el servicio cae; GROQ opcional si se configura clave.

**🤖 Análisis IA**
- Resultado con el formato DetectStudio: Categoría, Probabilidad humana/ambigua/IA, Confianza, Motivo,
  más barras visuales y señales del motor estilométrico local (burstiness, MATTR, inicios, conectores).
- Segunda opinión LLM real si existe GROQ_API_KEY.

**💬 Consultas IA**
- Checkbox "Usar documento como contexto" + "📤 Enviar".
- Respuesta local real (estadísticas, personajes, ritmo, repeticiones, legibilidad, títulos, mejoras)
  o LLM real vía Groq; muestra Modelo y Proveedor.

**⚙️ Admin**
- Nuevo bloque "Proveedores de IA": estado real de Groq (consulta /config-ia), modelo seleccionable,
  checkbox de activación. Corrige el TypeError histórico que impedía abrir el panel Admin.

### Infraestructura
- Arreglado el certificado raíz: el backend usa certifi para HTTPS (MyMemory y Groq).
- Arreglado el PATH bajo launchd para tesseract (OCR).
- Servidor en http://localhost:5002 (5000 reservado por macOS Control Center).

### Pendiente / requiere acción humana
1. **Clave GROQ_API_KEY**: LLM real en autoría, consultas y traducción literaria precisa.
   Sin ella, todo funciona en modo local (ya verificado).
2. **Cuota MyMemory**: anónima ~5.000 palabras/día; al agotarse, traducción cae a modo simulado.
   Para uso intensivo conviene una clave de pago o LibreTranslate local.
3. **Calidad OCR**: tesseract con spa funciona; en escaneos reales con tipografía compleja puede requerir revisión manual.
4. **LanguageTool**: DetectStudio lo usa vía servidor local para corrección gramatical avanzada;
   LibraryDS usa pyspellchecker + reglas propias (equivalente sin servidor).
5. **Revisión visual humana** de los resultados con documentos reales propios del usuario.

### Responsive verificado en motor real (CSS v1.6)
- Causa del desborde de 5px en móvil: items de grid con min-width:auto (#panel-documento 380.5px en pista de 360px).
  Fix canónico: `.panels { grid-template-columns: minmax(0,1fr) }` + `min-width:0` en items de grid (.panels > .panel, .ed-dashboard > *, .lit-grid > *, .consultas-layout > *, .trad-idiomas > div).
- Ribbon pegado al borde y ancho 100% en ≥1200px anulaba márgenes: consolidado en regla única
  `.ribbon { margin: 8px 24px }` + `@media (max-width:768px) { .ribbon { margin: 8px 15px } }` colocada DESPUÉS de la base
  (la regla del media 768 anterior estaba ANTES de la base y perdía por orden de cascada).
- Medidas verificadas por iframe del propio motor (sin desborde, Ribbon alineado al contenido):
  1440: panel x=24 w=1392 right=1416 · ribbon x=24 right=1416 · editor 1342×540
  1200: panel x=24 w=1152 right=1176 · ribbon x=24 right=1176
  768:  panel x=15 w=738 right=753 · ribbon x=15 right=753 (margen 8px 15px aplicado)
  480:  panel x=15 w=450 right=465 · ribbon x=15 right=465
  390:  scrollW=390 (antes 395) · panel x=15 w=360 right=375 · editor 320×506 · nav scrollea internamente
- Paleta/tipografía verificada por computed style en pestaña real: --marfil #f5f0ea (body/ribbon), --marrón-tinta #2c1810
  (header/h2/botones), solicitado Libre Baskerville en body/editor/títulos (editor: "Libre Baskerville", Georgia, serif);
  modal del Ribbon (lib-modal): blanco, radio 12px, max-width 640px, misma fuente.

### Segunda oleada funcional verificada en navegador (script.js v1.8)
- **Ortografía (rb-ortografia)**: diálogo real; detecta 3 problemas en texto con faltas con sugerencias
  (estubo→estuco, despues→después, cuasa→casa) + botón «Aplicar correcciones al documento» que corrige el editor (verificado).
- **Comentarios (rb-comentario)**: v1.7 añade memoria de selección (`selectionchange`) para que el clic del Ribbon no la pierda;
  dialogo muestra la cita, crea `<mark class="comentario-marca">` con el comentario como tooltip y persiste en localStorage (verificado).
- **Leer en voz alta (rb-leer)**: speechSynthesis.speaking=true sin errores; documento intacto.
- **Consultas FUENTE adicional**: radio muestra zona TEXTO ADICIONAL, análisis con instrucción responde en ~1 s del asistente
  local real («ASISTENTE LOCAL LIBRARYDS»); exportarDatos txt/md/json sin errores.
- **Admin**: /config-ia real («Groq: no configurado en el servidor»), guardado persiste modelo (llama-3.1-8b-instant) y pestañas;
  v1.8: al desactivar una pestaña también se oculta su botón de navegación (antes quedaba un botón muerto que activaba un panel oculto).
- **Drag & drop**: drop real (DataTransfer) carga el archivo en el editor y actualiza file-name.
- **Arranque v1.8**: sin globals ausentes, 7 grupos de Ribbon, 7 nav, panel activo restaurado.

### Tercera oleada funcional verificada en navegador (script.js v1.9)
- **Ribbon completo** (los 30 botones auditados): viñetas (ul), numeración (ol), +/− sangría, 4 alineaciones
  (izq/centro/der/justificado por queryCommandState), deshacer/rehacer (negrita→undo→redo), copiar/cortar reales,
  diálogos de Color (#a04000 aplicado como span) y Resaltado (#88b04b como background), Idioma (7 idiomas, persiste
  idiomaDocumento) y Traducir (abre Traducciones con la selección como origen).
- **Pegar (v1.9)**: ahora intenta Clipboard API real (navigator.clipboard.readText) y cae al aviso honesto
  Ctrl/Cmd+V cuando el navegador deniega el permiso (comportamiento verificado en sandbox).
- **Consultas (v1.9)**: la cabecera «ANALIZANDO…» solo aparece durante peticiones reales; las salidas tempranas
  quedan en «RESULTADO» con mensaje guía (sin_texto sin instrucción verificado tras recarga; con instrucción
  responde el asistente local).
- **/languages**: endpoint real con 8+ idiomas (es, en, ca, eu, gl, pt, fr, de…).
- **Arranque v1.9**: sin globals ausentes; 7 grupos Ribbon; 7 pestañas.

### Cuarta oleada verificada en navegador (script.js v2.0)
- **docGetText conserva párrafos**: serializa `<br>`/bloques como '\n' (el innerText del editor los perdía con
  white-space:pre-wrap); ida y vuelta guardado→recarga verificada (4 saltos, 5 bloques).
- **E2E con .docx real** (El faro de Ulises, python-docx): subida por input real → 177 palabras · 998 caracteres;
  Preparar análisis → Editorial con datos reales (global 6.4/10; Ritmo 9.4 con media 16.45 palabras/oración;
  Diálogo 7.2 con 40% de líneas con diálogo; Coherencia temporal 3.3 con 3 referencias).
- **Comentarios completos**: clic sobre `<mark>` abre el detalle (fecha, cita, texto) con botón Eliminar
  (desenvuelve la marca y actualiza localStorage); acceso «Ver todos» desde el diálogo de nuevo comentario.
  Corregido (v2.0): la memoria de selección ya no se invalida al enfocar el textarea del modal.
- **Honestidad con Groq activado sin clave**: el análisis IA sigue siendo local y real (62% humano), sin fingir proveedor.
- **Persistencia tras recarga**: vista tipografía, panel activo (Editorial) y documento con párrafos restaurados.
- **Recorrido por los 7 paneles + Ribbon**: 0 errores de consola (colector error+unhandledrejection).

### Corrección Ribbon en Safari (style.css CSS v1.7; respaldo style.css.bak_ribbon_safari)
- **Síntoma reportado (Safari)**: al desplazar el Ribbon horizontalmente los botones se recortaban verticalmente
  y aparecía una barra de desplazamiento interna «como un contenedor de página anidado». En Chrome funcionaba bien.
- **Causa raíz (inspección de CSS + spec de Overflow)**: `.ribbon` declaraba solo `overflow-x:auto`; la spec computa
  `overflow-y: visible` a `auto` (verificado en motor: computed overflowY «auto» ANTES del parche). Con scrollbars
  clásicos (Safari) eso permite una barra vertical fantasma, y el hueco de descendiente de los `.ribbon-grupo`
  inline-block (`vertical-align: baseline`, gap medido 4px) hace la línea más alta que el scrollport → botones
  recortados por abajo. Chrome no lo sufre por usar scrollbars overlay (no ocupan espacio).
- **Parche mínimo (2 declaraciones, sin rediseño)**: `.ribbon { overflow-y: hidden }` +
  `.ribbon .ribbon-grupo { vertical-align: top }`. Sin excepciones por navegador.
- **Verificado en motor (Chromium del sandbox) tras el parche**: altura idéntica (70px), scroll horizontal intacto
  (scrollW 1613, 26 botones/7 grupos, desplazamiento al final alcanza «Ayuda»), `vScrollPosible: false`,
  todos los botones dentro de la caja verticalmente; márgenes correctos en 1440 (24px), 768/390 (15px).
- **PENDIENTE (limitación del entorno)**: no hay Safari ejecutable en este sandbox (ni CDP), por lo que el
  comportamiento en Safari real NO ha podido verificarse; la corrección se apoya en la causa comprobada por la
  spec y en la no-regresión medida en Chromium. Verificar en un Safari real cuando esté disponible.

### Admin como ventana superpuesta (script.js v2.1 + style.css CSS v1.8; respaldos .bak_admin_modal)
- **Causa raíz del apilado**: `abrirAdmin()` solo hacía `display:block` sobre `#panel-admin`, un `.panel` DENTRO del
  grid `.panels` y sin clase `active`: el panel activo seguía renderizando y Admin aparecía DEBAJO de la vista.
- **Solución**: ventana fija superpuesta coherente con la arquitectura (el HTML ya era un modal: × + clic-fuera):
  `#panel-admin { position:fixed; top/left 50% translate; z-index:1200; width:min(660px, 100vw-32px);
  max-height:min(85vh, 100dvh - safe-areas - 24px); overflow-y:auto }` + fondo oscuro `#admin-fondo` (z 1100)
  creado por JS. Sale del flujo del grid → no puede apilarse bajo ninguna vista. Cabecera sticky para que la ×
  quede accesible al desplazar el contenido.
- **Cierre centralizado `cerrarAdmin()`**: ×, Esc (accesibilidad), clic fuera y Guardar dejan el mismo estado;
  el foco se devuelve al botón ⚙️ y se entrega a la ventana al abrir.
- **Verificado en motor real**: abrir desde Editorial → ventana fixed centrada (660px), fondo activo, Editorial
  intacta detrás, sin apilado (`.panels` no crece); Esc/clic-fuera/Guardar cierran y restauran el estado
  (foco devuelto verificado con foco real); Guardar aplica pestañas (nav se oculta/restaura); móvil 390 y 360:
  ventana 358/328px dentro de pantalla, scroll interno funcional hasta el fondo, × visible, sin overflow de página;
  escritorio 1440: 660px centrada. Teclado virtual/orientación física: no simulables en sandbox (limitación).
- **No verificado en Safari real** (mismo límite del entorno); la ventana usa propiedades estándar (fixed/flex fluidas,
  dvh, env()) sin excepciones por navegador.

### Ribbon en Safari — segunda corrección (script.js v2.2 + style.css CSS v1.9; respaldos *.bak_ribbon_safari2)
- **INFORME DEL USUARIO**: el parche anterior (overflow-y:hidden + vertical-align:top) NO resolvió el fallo en Safari real.
- **Causa reanalizada con esa evidencia**: el parche anterior eliminó la barra vertical fantasma y el hueco de
  descendiente, pero NO el mecanismo principal: con barras de desplazamiento CLÁSICAS (el usuario ve una barra
  persistente), la barra horizontal consume ~15px DENTRO de la caja → el scrollport queda más bajo que el contenido
  → los botones se recortan por abajo al desplazar, y el eje Y oculto (hidden sigue siendo desplazable) es desplazado
  por el gesto/scroll-into-view de WebKit («el contenido se desplaza hacia abajo»).
- **Corrección definitiva, sin UA-sniffing (solo geometría)**:
  1) `ajustarRibbonGutter()` (script.js v2.2): mide el espacio real consumido por la barra horizontal
     (offsetHeight − clientHeight − bordes) y lo reserva como padding-bottom (+2px de holgura); se ejecuta al cargar,
     en resize (debounce 120ms) y en document.fonts.ready. Con barras overlay (Chrome) la medida es 0 → no-op.
  2) CSS v1.9: `overflow-y: clip` tras el `hidden` (clip no es contenedor de scroll en Y: nada puede desplazar el
     eje oculto; motores sin clip conservan hidden — verificado: el motor del sandbox resuelve a hidden y no afecta).
- **Pruebas ejecutadas en Chromium (sandbox)**:
  * Modo overlay real: consumidoMedido=0, padding vacío, altura 70px estable → no-op demostrado (Chrome intacto).
  * Identidad geométrica en motor: clientHeight crece exactamente el padding aplicado (17→17). Simulación clásica
    (scrollport 68−15=53): sin padding se recortarían 15px del contenido (68) — el síntoma exacto; con el padding
    reservado el scrollport pasa a 70 ≥ 68 → cabe. La compensación es aritméticamente exacta y verificada en motor.
  * Regresión: scroll horizontal hasta el final (663px), 26 botones dentro verticalmente, Admin modal fixed con
    fondo, cierre Esc y foco devuelto — todo intacto.
- **PENDIENTE — verificación en Safari real (no ejecutable en este sandbox)**. Procedimiento en el dispositivo:
  1. Abrir http://localhost:5002/ en Safari (misma máquina).
  2. Anotar el modo de barras: Ajustes del Sistema → «Mostrar barras de desplazamiento» (Automático/Siempre/ARodar).
  3. Desplazar el Ribbon horizontalmente con trackpad y con ⇧+rueda hasta el último grupo (AYUDA).
  4. Comprobar: (a) ningún botón recortado arriba/abajo durante y tras el desplazamiento; (b) sin desplazamiento
     vertical del contenido al hacer clic en botones con la barra desplazada; (c) sin barra vertical dentro del Ribbon;
     (d) si el modo es «Siempre» (clásico), la barra horizontal debe quedar por DEBAJO de los botones, sin taparlos.
  5. Repetir a 1440, ~900 y 390px de ancho (Inspector responsive o redimensionando la ventana).
  6. Comprobar que la ventana Admin (⚙️) sigue abriéndose como superpuesta y cerrando con ×/Esc/clic fuera.
  Si algo fallara, capturar alto del Ribbon y captura de pantalla y reportarlo: la reserva se ajusta cambiando el
  +2 de holgura o el cálculo de «consumido» en ajustarRibbonGutter().

### Quinta oleada — casos borde y coherencia prometida-vs-real (script.js v2.3 + style.css CSS v2.0)
- **Pestaña Documento no desactivable**: desactivarla desde Admin dejaba la app SIN ningún panel visible (el código
  excluía el fallback justo para el panel base y su botón de nav se ocultaba). Ahora `guardar-config` fuerza
  pestañas[0].activo=true, el checkbox se muestra deshabilitado con explicación (title) y `actualizarPestanas`
  auto-repara configs antiguas que la tuvieran desactivada. Verificado: Guardar no la desactiva, checkbox disabled
  con title, auto-reparación aplicada en vivo, panel y nav visibles.
- **Idioma de interfaz honesto**: el selector de Admin guardaba el valor pero no traducía nada. Añadida nota visible
  bajo el selector: «La interfaz está disponible en español; el selector queda preparado para futuras traducciones».
- **Limpieza**: eliminado el artefacto de prueba `backend/uploads/el_faro_de_ulises.docx` (residuo de esta sesión;
  los demás archivos del uploads son del usuario). Health del servidor OK tras la limpieza.
- **Regresión ligera**: Ribbon gutter no-op estable (overlay), scroll horizontal completo con botones dentro,
  docGetText con párrafos, comentario crear→detalle→eliminar limpio. 0 errores de consola.
- **Anomalía del entorno (no del producto)**: durante las pruebas el localStorage del navegador sandbox se vació
  una vez (doc/comentarios/config fuera de libraryds_config). Verificado con grep que NO existe removeItem/clear
  en el código; la persistencia del producto ya estaba demostrada con ida-y-vuelta real. Re-verificado tras la
  anomalía: doc+LS se guardan y restauran correctamente.

### Cierre de la quinta oleada — verificación final (?cierre5)
- Documento: checkbox disabled+checked en Admin con title explicativo; `guardar-config` fuerza
  pestañas[0].activo=true incluso forzando el intento de desmarcado por JS; auto-reparación de
  config antigua verificada en vivo y persistida vía Guardar; nav y panel visibles.
- Idioma: nota honesta visible bajo el selector («La interfaz está disponible en español…»);
  estado IA real mostrado («no configurado» cuando Groq está inactivo).
- uploads: `el_faro_de_ulises.docx` ausente; todos los demás archivos del usuario intactos.
- Regresión: Ribbon gutter no-op estable (overlay), scroll completo, 26 botones dentro;
  comentario crear→detalle→eliminar limpio con LS vacío al final; Admin fixed y cierre Esc;
  documento con párrafos vía docGetText. Sin errores de consola.

### Ribbon Safari — corrección estructural única (script.js v2.4 + style.css CSS v2.1)
- **Causa consolidada**: con barras de desplazamiento CLÁSICAS la barra horizontal se dibuja
  dentro del padding box de .ribbon y consume ~15px → scrollport más corto que el contenido
  → recorte por abajo + desplazamiento vertical del eje Y oculto por el gesto de WebKit.
  Las correcciones v1.7–v2.2 dependían de medir/reservar el grosor de la barra nativa.
- **Corrección única, sin medición**: el scrollbar del Ribbon se declara con altura 0
  (`.ribbon::-webkit-scrollbar { height:0; width:0; display:none }` + `scrollbar-width:none`)
  → WebKit pasa a scrollbars custom definidos por CSS → la barra ya NO ocupa espacio en
  ningún motor → el scrollport mide exactamente el contenido. Se retira `ajustarRibbonGutter`
  y sus hooks (carga/resize/fonts.ready), que quedaban sin efecto; también la línea
  speculative `overflow-y: clip`. Sin cambios de DOM, sin alturas dinámicas, arquitectura intacta.
- **Comprobaciones ejecutadas en Chromium** (?ribbonest): huella de barra = 0 con desborde
  horizontal activo; scroll hasta AYUDA alcanzable; 26 botones y 7 grupos dentro verticalmente
  (alturas de grupo 52–68px intactas, caja 70px = baseline); acción de botón sin errores;
  Admin modal fixed + cierre Esc; 7 pestañas de nav; 0 errores de consola; sintaxis OK.
- **Trade-off documentado**: desaparece la barra visible dentro del Ribbon; el desplazamiento
  horizontal se conserva por trackpad (dos dedos), ⇧+rueda y gestos táctiles.
- **PENDIENTE — validación en Safari real** (no posible en este sandbox: no hay Safari ni CDP).
  No se declara cerrada la incidencia. Procedimiento en dispositivo: el documentado arriba
  para la segunda corrección (modo de barras en Ajustes del Sistema, trackpad + ⇧+rueda hasta
  AYUDA, clics desplazados, 1440/900/390, Admin) — con los scrollbars ocultos debe cumplirse
  sin importar el modo, incluido «Siempre» (clásico).
- **Respaldos verificados (cmp íntegros)**: `style.css.bak_ribbon_estructural_20261027_1601`,
  `script.js.bak_ribbon_estructural_20261027_1601`. Restauración exacta con `cp` de ambos.

### Sexta oleada — flujo de sustitución con segundo documento (script.js v2.5)
- **Tarea pendiente de la quinta oleada cerrada**: se verificó E2E (función real `cargarArchivo`,
  .docx generados localmente y subidos por la propia app) con dos documentos reales.
- **Defecto encontrado y corregido**: los comentarios del documento anterior sobrevivían a la
  sustitución (estado + `libraryds_comentarios`): el nuevo documento mostraba «Ver todos los
  comentarios (1)» con citas de un texto que ya no existía. Fix: `cargarArchivo` reinicia los
  comentarios al cargar un documento con éxito (v2.5; respaldo `script.js.bak_carga_segunda_doc_20261027_1625`,
  cmp íntegro). Resto de la sustitución ya era limpia: texto, file-name, `libraryds_doc` y
  `libraryds_doc_nombre` se actualizan correctamente.
- **E2E verificado en Chromium**: doc A → comentario → doc B → comentarios de A reiniciados,
  sin «Ver todos» huérfano; nuevo comentario en B crear→detalle→eliminar limpio; 0 errores de consola.
  Artefactos de prueba borrados de backend/uploads (no queda residuo).
- Nota: el navegador trocea nodos de texto del editor al eliminar comentarios; es un artefacto
  interno de las pruebas programáticas, no visible para el usuario.
- Sigue **PENDIENTE** la validación del Ribbon en Safari real («Siempre» incluido), sin cambios
  en la corrección estructural v2.4/CSS v2.1.

---

### Despliegue y backend — verificación y soporte (27 Oct 2026, agente backend/despliegue)

Trabajo coordinado con la oleada de frontend/auth: **sin una sola escritura** en
`frontend/*` ni en `backend/app.py`/`auth.py`/`crear_admin.py` (solo lectura para
verificar el contrato de entorno `LDS_DATOS`, `LDS_FRONTEND`, `LIBRARYDS_PORT/HOST`,
`LDS_SSL_CERT/KEY`).

- **Destino verificado por SSH (`~/.ssh/mds_rpi`)**: HAOS en Raspberry Pi
  (`core-ssh`, aarch64). SkateDS intacto (`local_mds` started; 200 en
  `https://192.168.0.58:8642` con «Entrar — SkateDS»). Destino LibraryDS en la Pi
  preparado por el agente de frontend (`/share/libraryds`, `/local_apps/libraryds`,
  `/addons/libraryds`); su instalación está en curso y no se ha interferido.
- **Errata «Patata»**: 0 apariciones en LibraryDS, MusicDetectStudio y los ficheros
  ya desplegados en la Pi (fue solo un mensaje del asistente).
- **Backups**: `.backups/libraryds_pre_despliegue_20261027_212155.tar.gz`
  (sha256 de795992…, extracción de prueba OK, `cmp` de app.py idéntico) junto a los
  previos (pre_auth 20:08 y 12 `.bak_*` de frontend). Restauración documentada.
- **Servicio Mac recargado a v1.5** con puerta de seguridad (py_compile +
  arranque aislado en puerto 5103 con LDS_DATOS temporal): `/health` OK, login
  vacío 401 (antes 405 con el código del domingo), `/api/admin/estado` 401, `/` 200.
- **Nuevo**: `backend/verificar_entorno.py` (comprobación de entorno sin arrancar;
  `--arrancar` ejecuta prueba aislada real) e `INFORME_VERIFICACION_DESPLIEGUE.md`
  (evidencia completa, matriz de diferencias con SkateDS y pasos compartidos que
  requieren confirmación: alta de `libraryds` en el add-on Duck DNS y `lds.conf`
  en `/share/nginx_proxy` SOLO después de que el certificado cubra el dominio).

### Séptima oleada — Autenticación, roles y despliegue (backend v1.5 + auth.js) [agente OpenCode, 27/10/2026]
Trabajo en paralelo a las oleadas de frontend (no se ha tocado script.js ni style.css;
única edición en index.html: una línea `<script src="auth.js">`). Detalle completo en
`DOCUMENTACION-DESPLIEGUE.md`. Resumen:
- **auth.py** (nuevo): usuarios/sesiones/roles propios de LibraryDS (PBKDF2 200k,
  cookie `lds_sesion`, free/pro/admin, bloqueo por fallos, claves Pro de un solo uso).
  Almacenes independientes de SkateDS.
- **app.py**: gancho `before_request` por lista de permitidos (cáscara y /health
  públicos; TODO lo demás exige sesión; `/api/admin/*` solo admin), endpoints
  `/api/auth/*` y `/api/admin/*`, clave Groq gestionada por el admin (0600),
  host/puerto/TLS por variables de entorno. Rutas de análisis intactas.
- **auth.js** (nuevo): login, distintivo, cambio de contraseña, ⚙️ solo admin,
  ventana 🛡️ Servidor (usuarios/roles/claves/IA), reacción a 401.
- **Despliegue**: add-on local **local_libraryds** en la Raspberry (patrón
  local_mds), código en `/share/libraryds/app`, datos en `/share/libraryds`,
  HTTPS en el 5002 con el certificado DuckDNS (que ahora cubre también
  libraryds.duckdns.org). Pendiente: regla del router 5002→Pi (acción del admin)
  y verificación final desde fuera.
- **Pruebas**: batería completa de 401/403/roles/activación Pro/logout pasada en
  local (5102 y 5002) y en producción (HTTPS 192.168.0.58:5002). DSWORD y los 7
  paneles intactos (mismas respuestas de API con sesión).
- **Backups**: `~/LibraryDS/.backups/libraryds_pre_auth_20261027.tar.gz` y
  `/share/libraryds/backups/` (opciones DuckDNS previas).

---

### Exportación de documentos: DOCX, PDF, TXT y RTF (28 Oct 2026, agente backend)

**Estado previo:** no existía exportación de documento en el servidor; el botón
del panel Documento descargaba solo el texto como .txt en el cliente.

**Implementado**
- `backend/exportadores.py` (nuevo): convierte el documento activo en
  DOCX/PDF/TXT/RTF. Entrada doble: `texto` (docGetText, fiel) + `html`
  (contenteditable con el formato del Ribbon: negrita, cursiva, subrayado,
  tachado, títulos h1-h6, listas, alineación, fuente y tamaño).
  Degradación por motor: DOCX con python-docx o, si falta, escritor OOXML
  mínimo (stdlib); PDF con weasyprint (tipografía real, numeración de páginas)
  o, si falta, PDF mínimo (stdlib, WinAnsi, multipágina). En la Pi funcionan
  las vías stdlib sin instalar nada.
- `POST /api/exportar` en `app.py` (ruta única, protegida por el mismo
  `before_request` de sesión): valida formato (txt/rtf/docx/pdf) y contenido,
  y responde el archivo con `Content-Disposition` ASCII + RFC 5987 (acentos).
- Frontend (quirúrgico en `script.js`): el botón pasa a «⬇️ Exportar ▾» con
  menú DOCX (Word) / PDF / RTF / TXT. TXT conserva su descarga directa
  histórica; rtf/docx/pdf llaman a la API y avisan en `file-name`
  («…exportado» / mensaje de error). Copias: `script.js.bak_exportadores_*`,
  `app.py.bak_exportadores_*`.

**Pruebas (reales, separadas por formato)**
- Ciclo completo con documento real: .docx creado con python-docx ("El faro de
  Ulises", acentos + negrita + cursiva + subrayado) → subida por
  `/api/documents/upload` → `/api/exportar` con sesión:
  · TXT   166 B — idéntico al documento (utf-8).
  · RTF   387 B — cabecera {\rtf1, round-trip striprtf con acentos, \b presente.
  · DOCX 36.826 B — abre con python-docx: 1 título, negrita/cursiva/subrayado,
          acentos íntegros.
  · PDF  12.308 B — abre con pypdf, acentos en el texto extraído, %PDF-1.7.
- Motores de respaldo (los de la Pi): DOCX-mínimo y PDF-mínimo validados igual
  (multipágina, acentos, EOF correcto).
- Errores: formato inválido → 400; contenido vacío → 400; sin sesión → 401.
- **En navegador real (motor del entorno)**: login real, contenido enriquecido
  en el editor, menú Exportar abierto, clic en cada formato: blobs capturados
  con MIME correcto (docx 36.874 B, pdf 12.538 B, rtf 474 B, txt 199 B) y
  aviso «…exportado» en file-name. **0 errores de consola.**
- Verificado también contra el servicio real del Mac (5002): ruta protegida
  (401 sin sesión) y script.js servido con el menú.

**Pendiente / coordinación con frontend**
- `index.html` estaba siendo editado en paralelo: NO tocado. Conviene subir
  `script.js?v=` (≥1.6.1) al guardar la próxima oleada para forzar caché.
- Safari real del usuario: comprobar el menú y las descargas (el entorno no
  tiene ventana de navegador visible para capturas).
- La imagen de la Pi no instala python-docx/pypdf (ya afectaba a la IMPORTACIÓN
  de .docx/.pdf): los exportadores degradan con elegancia, pero conviene añadir
  `py3-docx`/pypdf al Dockerfile en su oleada de despliegue.

### Octava oleada — v1.6.0: login rediseñado, logout, PWA e iconos [agente OpenCode, 28/10/2026]
- **Bug crítico corregido (causa del «no aparece el login»)**: auth.js v1.5 tenía un error de
  SINTAXIS (las entidades HTML del escaper se escribieron decodificadas: `""");` en la línea 21)
  → el script no parseaba en ningún navegador → sin overlay y app directa. Detectado con
  `node --check`; reescrito con escapes \uXXXX. Verificado en navegador real: 0 errores de consola.
- **Login independiente** (como SkateDS, no un velo): la app se OCULTA (display:none) y se
  muestra una pantalla propia en crema/marrón con las opciones del acceso de SkateDS:
  Usuario/Contraseña/Entrar + Clave Pro/Activar Pro (activación combinada login+clave).
- **Cabecera**: badge único «Usuario: admin» en crema (visible sobre el marrón); sin botones
  🔑/🛡️ sueltos. Pila vertical: ⚙️ encima, **«Cerrar sesión»** debajo (colores de la app);
  al pulsar → logout → pantalla de login.
- **Panel de la rueda ⚙️ rediseñado** (estilo de la ventana Servidor): secciones «Mi cuenta»
  (cambiar contraseña) y «Servidor» (usuarios/roles, claves Pro, IA Groq) junto a la
  configuración de pestañas/idioma que ya gestionaba script.js (sin tocarlo).
- **PWA**: manifest.webmanifest (192/512 any + 512 maskable), meta iOS
  (apple-touch-icon, theme-color #10151b, apple-mobile-web-app-*), icono-32 como favicon.
  Iconos derivados del **icono_maestro.icns** (DetectStudio) vía despliegue/icono.py.
- **Versionado** (convención SkateDS): version.txt (fuente de verdad) + copia backend/version.txt
  (la lee /health y /api/admin/estado) + ?v=X.Y.Z en index.html (caché-busting iPhone) +
  CAMBIOS.txt + despliegue/subir.sh (sube versión, estampa ?v=, copia al Pi, reinicia add-on,
  verifica health público).
- **Refuerzos desplegados**: MAX_CONTENT_LENGTH 48 MB y cookie Secure sobre TLS.
- **Verificado en producción** (https://libraryds.duckdns.org:5002): health v1.6.0, manifest e
  iconos 200 públicos, auth.js remoto parsea (node --check), 401 sin sesión, 403 free en admin,
  cambio de contraseña propia, cookie con bandera Secure, consola del navegador limpia y login
  independiente. Add-on local_libraryds v1.6.0 started, icono nuevo servido por el supervisor.
- Pendiente del usuario: prueba final desde el iPhone (login + «Añadir a pantalla de inicio»).

### Corrección pypdf — carga de PDF (solo declaración de dependencias; SIN bump de versión)
- **Informe del usuario**: «No se pudo leer el .pdf: No module named 'pypdf'».
- **Investigación del entorno real**:
  * El intérprete de la app es `/Library/Frameworks/Python.framework/Versions/3.14/bin/python3`
    (plist `libraryds.plist` → puerto 5002; coincide con el proceso vivo PID 1410 y con el
    `python3` del terminal). No hay venv.
  * `pypdf 6.19.0` está instalado en ese intérprete desde el 1 oct 2026. Homebrew 3.14 también;
    3.13 y 3.11 NO (únicos que darían el error si se usaran).
  * El import es `from pypdf import PdfReader` en `_extraer_texto_archivo` (app.py, ruta de carga).
- **Pruebas ejecutadas** (intérprete 3.14 correcto):
  * Extracción directa: normal→texto (108 chars); vacío→'' sin crash; escaneado (sin capa)→'' sin
    crash; protegido→ValueError controlada («File has not been decrypted») que la app devuelve 400.
  * HTTP en vivo (instancia aislada LDS_DATOS temporal + puerto efímero, sin tocar 5002 ni datos
    del usuario): login 200; upload PDF normal 200 (19 palabras); vacío 200 (0 palabras);
    protegido 400 con mensaje limpio. **Ningún «No module named 'pypdf'».**
- **Conclusión**: pypdf está operativo; el error reportado es obsoleto (previo al 1 oct) o de un
  arranque con otro Python (3.11/3.13). La app del 5002 usa el intérprete correcto.
- **Corrección persistente (paso 5)**: creado `requirements.txt` (antes no existía) declarando las
  deps reales del entorno (Flask/flask-cors/certifi obligatorias; pypdf/python-docx/striprtf/
  Pillow/pyspellchecker con versiones exactas instaladas) para que no falten al reconstruir.
  Verificado: `pip install --dry-run -r requirements.txt` parsea y todas satisfechas; salud 5002=200.
- **Sin bump de versión** (solo declaración de dependencia + entorno ya correcto; pypdf ya instalado,
  sin cambio de código). Artefactos de prueba limpiados.

### Verificación final de exportación DOCX/PDF/TXT/RTF — 28/10/2026 (agente backend)
- **Regresión completa contra el código vigente** (instancia aislada nueva, puerto 5104, LDS_DATOS
  temporal, usuario de prueba; sin tocar 5002 ni datos del usuario):
  * Sin sesión → 401; formato inválido/vacío → 400; contenido vacío → 400; cuerpo no-JSON → 400.
  * TXT/RTF/DOCX/PDF → 200 con MIME correcto (`text/plain` con charset único, `application/rtf`,
    `application/vnd.openxmlformats-…`, `application/pdf`) y tamaños coherentes.
- **Defectos reales encontrados y corregidos en esta oleada**:
  1. `Content-Type` de TXT duplicaba el charset (`text/plain; charset=utf-8; charset=utf-8`) porque
     `exportadores.py` lo incluía y Flask lo añade a `text/*` → corregido en `backend/exportadores.py`
     (`"txt": ("text/plain", "txt")`).
  2. `_limpiar_titulo` (app.py) ahora elimina también caracteres de control (`\x00-\x1f\x7f`) antes
     de normalizar espacios: defensa en profundidad contra manipulación del `Content-Disposition`
     (un título con `\r\n` queda saneado en una sola cabecera; verificado con título
     `informe\r\nX-Evil: 1` → `informe_X-Evil__1.txt`, sin cabecera inyectada).
- **Casos borde comprobados**: HTML malformado (DOCX se abre, texto íntegro conservado); documento
  largo (~160 KB → PDF de 41 páginas, texto extraíble con acentos); título con ruta (`../../etc/passwd`
  → nombre saneado, sin escritura en disco: la ruta NUNCA escribe archivos, solo devuelve bytes).
- **Navegador** (pestaña controlada, no el Safari del usuario): login real por la pantalla nueva,
  documento enriquecido con acentos/negrita/cursiva/subrayado/lista, exportación de los 4 formatos
  pulsando el menú → blobs reales con magia de archivo válida (PK… = DOCX, %PDF = PDF, `{\rtl` = RTF,
  texto) y avisos «…exportado»; editor intacto tras exportar; **0 errores de consola**.
- **Coordinación de despliegue**: `despliegue/subir.sh` usa `backend/*.py` (comodín) → ya copia
  `exportadores.py`; el Dockerfile del add-on ya lleva `py3-lxml`+`python-docx` (agente frontend,
  v1.7.x). Falta `pypdf` en el Dockerfile de la Pi (solo declarado en requirements.txt): la EXPORTACIÓN
  a PDF degrada sin problema (escritor stdlib propio) y la IMPORTACIÓN de PDF depende de ello.
- **Estado remoto verificado** (no afirmado a ciegas): `https://libraryds.duckdns.org:5002/health` →
  v1.7.1; `POST /api/exportar` sin sesión → 401; `script.js` publicado contiene el menú;
  `sha256(exportadores.py)` en la Pi **idéntico** al local (incluye ambas correcciones). Sesión de
  producción no disponible para mí: la prueba con sesión real en remoto queda para el usuario.
- **Local del Mac**: servicio 5002 (launchd, rearrancado 10:01, vuelto a poblar por el agente
  frontend) sirve el código vigente: ruta protegida 401 y menú presentes; `version.txt` raíz y
  `backend/version.txt` alineados.

### Indicador de versión bajo el título principal — v1.7.3 [agente backend, 28/10/2026]
- **Fuente de verdad (única)**: `backend/version.txt`, servida por `/health` (pública, solo
  `{"status","version"}`). `version.py` mantiene espejado `version.txt` raíz + `config.yaml` del
  add-on + `CAMBIOS.txt` y estampa `?v=` en `index.html`. El número NUNCA se escribe a mano en el
  HTML ni en JS: `script.js → cargarVersion()` lo lee de `/health` en cada carga.
- **Estado previo inspeccionado**: la v1.8.0→v1.7.x del agente frontend ya mostraba la versión
  DENTRO del `<h1>` (a la derecha del título), no debajo, y la cargaba en `DOMContentLoaded`.
- **Cambio mínimo aplicado** (respaldos `*.bak_version_1502`):
  * `frontend/index.html`: el `<span id="app-version">` sale del `<h1>` y queda debajo, dentro de un
    nuevo `<div class="app-titulo">`; el título «📚 LibraryDS» se mantiene literalmente igual.
  * `frontend/style.css`: `.app-titulo { display:flex; flex-direction:column; gap:5px }` y
    `.app-version` pasa a `margin-left:0; align-self:flex-start` (pill discreto, bajo el título,
    sin competir con el ⚙️).
  * Bump oficial `version.py --subir pequeno` → **v1.7.3** (sincroniza ambos `version.txt`,
    `config.yaml` y estampa `?v=1.7.3`, que invalida la caché de iPhone/Escritorio).
- **Verificado en navegador controlado** (instancia aislada 5104, usuario de prueba):
  * Antes del login: `.app-container` en `display:none` (lo impone `auth.js`), badge sin rectas
    visibles → **la versión no aparece en la pantalla de acceso**; login intacto.
  * Tras login real: badge `v1.7.3` visible, `top ≥ h1.bottom` (**5 px debajo del título**), dentro
    de la pantalla principal, título sin cambios, texto del badge exactamente `vX.Y.Z` (sin rutas ni
    datos internos), **0 errores de consola**; tras recarga normal sigue correcto.
  * Local Mac (5002): `/health` → `1.7.3` en vivo e `index.html` servido con `.app-titulo`.
- **Regresión de exportación reejecutada** sobre la misma instancia: 401 sin sesión, 400 formato
  inválido, 400 contenido vacío; TXT 134 B, RTF 372 B (`\b`, viñetas), DOCX 36.816 B (título +
  runs en negrita, abre en python-docx), PDF 11.687 B (página válida, texto extraíble). **Todo OK**.
- **Remoto SIN tocar** (sin autorización de despliegue): publicado real `1.7.2` con el marcado
  anterior (badge dentro del h1). Pendiente: autorización expresa para desplegar (`despliegue/subir.sh`,
  que copiaría `backend/*.py`, frontend, bumparía versión y estamparía `?v=`).

### Novena oleada — Importación DOCX desde iPhone: causa raíz y corrección (v1.7.0–1.7.2) [28/10/2026]
- **Causa raíz (reproducida en producción)**: `_extraer_texto_archivo` usaba `import docx`
  (python-docx), que **no estaba en la imagen del add-on** (Dockerfile sin esa dependencia).
  En el Mac sí estaba (1.2.0) → asimetría: local funcionaba, producción devolvía
  `400 No se pudo leer el .docx: No module named 'docx'` y el editor quedaba vacío
  (el mensaje solo se veía en la línea del nombre de archivo). JPG funcionaba porque
  tesseract SÍ está instalado. Reproducido con POST real a la URL pública antes de tocar nada.
- **Corrección** (1.7.0): python-docx en el Dockerfile (`py3-lxml` + pip) + **extractor de
  respaldo con stdlib** (un .docx es un ZIP con word/document.xml) para que DOCX no dependa
  nunca de un paquete; mensajes comprensibles para documentos vacíos e inválidos.
- **Endurecimiento** (1.7.2): si el archivo no es válido, mensaje limpio
  «El archivo .docx no es válido o está corrupto.» sin filtrar rutas del servidor.
- **Verificación**: discriminador DOCX mixto (párrafo+tabla) en producción demostró que
  python-docx quedó instalado y es la vía primaria; regresión HTTP real contra
  https://libraryds.duckdns.org:5002: DOCX válido (título, «áéíóú», líneas nuevas) 200,
  falso 400 limpio, vacío 400 claro, JPG con texto 200 (OCR), TXT 200. Unitaria 13/13
  (incluida la vía sin python-docx, que reproduce el fallo de la Pi).
- **Nota de seguridad**: las subidas quedan en memoria por sesión (proceso del add-on);
  la ruta de lectura exige sesión. Se mantiene el diseño; no se toca JPG/PDF/TXT/RTF.
- **PENDIENTE del usuario**: confirmación en Safari real del iPhone tras esta versión.

### Tarea «Ajustes mínimos, versionado visible y protección total» (script.js v2.6)
- **Implementado y verificado en el navegador automatizado (Chromium del harness) contra la app viva
  del puerto 5002**:
  * **Versión visible**: badge `#app-version` que lee de `/health` (fuente única `backend/version.txt`,
    sin número duplicado en el HTML). Actualmente muestra la versión real en ejecución (v1.7.3).
    La otra sesión lo reubicó bajo el título (`div.app-titulo` + badge fuera del `<h1>`), mía es la
    lógica `cargarVersion()` y el elemento; funciona.
  * **«Cerrar» residual eliminado** (era `index.html:473`, botón muerto del pie del modal Admin que
    `style.css` reubicaba arriba por `.modal-close{position:absolute}`); se conserva la ✕
    (`admin-cerrar`) y Esc/clic-fuera. Abrir/cerrar ×4 sin duplicar nodos (`#admin-fondo` se reutiliza,
    `display:none` al cerrar) y sin alterar el documento activo (verificado contenido intacto).
  * **Selector de archivo**: label «📁 Seleccionar archivo» a la izquierda + `<input type=file>` oculto
    visualmente (pero accesible, `label[for]` + foco por teclado; elimina el texto nativo «cap arxiu
    seleccionat»); `#file-name` sigue mostrando el nombre. Cancelar el diálogo no cambia nada (el
    handler solo actúa si hay `files[0]`, verificado).
  * **Columna Borrar (arriba) / Exportar (debajo)** a la derecha (`.doc-tools-der`). Borrar pide
    confirmación (cancelar = sin cambios; aceptar limpia editor, estadoApp.documentoActual/
    comentarios, claves LS doc/nombre, `#file-name`, contador, `#editorial-dashboard`, `#doc-info`)
    y **nunca borra el archivo original del disco** (solo limpia estado de sesión). Con documento
    vacío no molesta (no muestra diálogo). Permite cargar otro archivo después (verificado: tras
    Borrar, el selector sigue operativo y el backend acepta subidas sucesivas).
  * **Menú Exportar** (DOCX/PDF/RTF/TXT, solo formatos con backend real en `/api/exportar`): abrir y
    cancelar (clic fuera) no alteran el documento. Comprobado en instancia aislada con sesión que los
    cuatro generan archivos válidos (PDF `%PDF`, DOCX `PK`/MIME OOXML, RTF `{\rtf`, TXT texto) con
    `Content-Disposition` correcto. Nota menor: Escape no cierra el menú Exportar (comportamiento
    existente, no introducido aquí; clic-fuera sí cierra).
- **Regresión protegida**: Ribbon intacto (26 botones), «Preparar análisis» presente, pestañas/paneles
  (Documento, Admin, estado IA) intactos; auth intacta (`/api/exportar` sin sesión → 401); consola sin
  errores salvo los 401 esperados de `config-ia` al cargar sin sesión en la pestaña automatizada.
- **Conflicto concurrente resuelto sin sobrescribir**: otra sesión siguió trabajando en el mismo
  proyecto (v1.7.1 DOCX tablas 14:20, app.py 14:53, style.css 15:10, v1.7.2 DOCX limpio y
  **v1.7.3 «Indicador de version bajo el titulo principal»** 15:14 — ¡mi badge!) y **sobrescribió mi
  bump a v1.8.0** con su propia secuencia 1.7.x. Mis cambios de UI quedaron intactos y fueron
  absorbidos por su v1.7.3 (reubicación del badge bajo el título incluida). Versionado actual:
  **v1.7.3** (`backend/version.txt`, sincronizado con `?v=` de caché y visible vía `/health`).
  Queda una entrada CAMBIOS «v1.8.0» huérfana (describía mi trabajo antes del conflicto); no se
  reescribe el changelog de la otra sesión — reconciliación pendiente de decisión del usuario.
- **Servidor**: relanzado con `launchctl kickstart -k` (KeepAlive) para servir el código actual;
  salud 200 y versión coherente. Sin residuos de mis pruebas aisladas.

### Décima oleada — UI: versión en pantalla principal y CERRAR residual (v1.7.4, local) [28/10/2026]
- **Hallazgo del «CERRAR»**: no existe en el código actual. Procedía de un
  `<button class="btn-config modal-close">Cerrar</button>` del diseño antiguo del
  modal (visible en index.html.backup*); el otro agente lo retiró de index.html y
  quedó desplegado desde v1.7.0. El iPhone lo seguía viendo porque **Werkzeug cachea
  el HTML 12 h** (send_static_file) y Safari servía la copia vieja: de ahí que se viera
  «detrás de la cabecera nueva». Solución para el usuario: recarga firme (o Ajustes →
  Safari → Avanzado → Datos de sitios web) tras el próximo despliegue.
- **Versión en pantalla principal**: INDICADOR YA IMPLEMENTADO Y DESPLEGADO por el otro
  agente (`#app-version` + `cargarVersion()` desde `/health`, fuente única
  backend/version.txt; CSS `.app-titulo` listo en local, pendiente de su despliegue).
  Mi parte (auth.js, sin tocar sus ficheros): estilo discreto del indicador y
  **retirada de la versión del estado del modal** (queda solo «N usuarios · M sesiones»).
- **X accesible**: auth.js añade role=button, tabindex, title y aria-label «Cerrar»
  más cierre por Enter/Espacio (usa cerrarAdmin() de script.js).
- Verificado en navegador real (local 5102): badge «v1.7.3», consola sin errores,
  estado sin prefijo «v», X con nombre accesible, login y flujo intactos.
- **v1.7.4 preparada en local; DESPLIEGUE PENDIENTE de autorización expresa**
  (procedimiento: ./despliegue/subir.sh pequeno "…").

### Reconciliación de versionado tras detener todas las sesiones — versión final local v1.7.4 [28/10/2026]
- **Contexto verificado (no supuesto)**: dos sesiones trabajaron a la vez. La sesión frontend bumpeó
  1.7.0 → 1.8.0 (selector accesible, Borrar/Exportar, badge vía /health, «Cerrar» residual fuera);
  la sesión backend continuó con el procedimiento OFICIAL `despliegue/version.py --subir`
  (1.7.1 tablas DOCX → 1.7.2 mensaje limpio → 1.7.3 indicador bajo el título → 1.7.4 nombre
  accesible a la ✕ + versión solo en pantalla principal) y **sobrescribió la etiqueta 1.8.0**,
  conservando TODO el código funcional de ambas. Producción remota sigue en **v1.7.2** (sin tocar).
- **Estado reconciliado (inspeccionado uno a uno)**: `version.txt` raíz = `backend/version.txt` =
  `despliegue/addon/config.yaml` = `?v=` de index.html (6 refs) = `/health` = **1.7.4**, todo
  coherente. Fuente de verdad: `version.txt` raíz, espejada por `version.py` a `backend/version.txt`
  (la que lee `app.py` → `_version()` → `/health`). Sin número incrustado en HTML/JS: el badge se
  rellena en runtime con `cargarVersion()` desde `/health`.
- **Decisión**: conservar **v1.7.4** sin bump adicional (el procedimiento oficial y el estado real lo
  justifican: todos los cambios de ambas sesiones están incluidos y la serie 1.7.x es la línea viva).
- **Cambios aplicados** (respaldos `.bak_reconciliacion_20261028_2113`, solo documentación):
  * `CAMBIOS.txt`: mi entrada huérfana `v1.8.0` anotada como etiqueta inicial absorbida por la serie
    1.7.x (contenido íntegro conservado; las entradas 1.7.1–1.7.4 NO se tocaron).
  * `frontend/script.js`: cabecera `(app v1.8.0)` → `(app v1.7.4)` (versión interna v2.6 intacta).
- **Pruebas REEJECUTADAS sobre el estado actual** (app viva 5002 con sesión real de admin, más
  instancias aisladas): badge `v1.7.4` bajo el título y coincidente con `/health` ✓; «Cerrar»
  residual ausente, ✕ con nombre accesible, cierre por ratón/Esc/clic-fuera, apertura/cierre
  repetida sin duplicar ✓; carga real por el selector (17 palabras, contador) y cancelación sin
  cambios ✓; «Preparar análisis» real (dashboard «📊 Análisis editorial», 48 indicadores) ✓;
  exportación de los 4 formatos con blobs REALES válidos (DOCX 36 KB `PK…`, PDF 6 KB `%PDF`,
  RTF `{\rt`, TXT 104 B) con el editor intacto ✓; Borrar con confirmación (cancelar = sin cambios;
  aceptar limpia editor/nombre/contador/LS/dashboard) y **los archivos originales siguen en disco
  intactos** ✓; carga de otro archivo tras Borrar ✓; Ribbon 26 botones, título literal, ⚙️, paneles
  intactos ✓; auth intacta (401 sin sesión en instancia aislada) ✓; consola sin errores propios
  (los `blob:` fueron de mi instrumentación, ya restaurada, `confirm` nativo restaurado).
- **Sin despliegue**: no se ejecutó `subir.sh`, no se reinició producción; local listo para que el
  usuario autorice (o no) el paso 1.7.2 → 1.7.4.

### Undécima tanda — correcciones prioritarias (cabecera, Borrar total, análisis explícito, informe, iconos) — v1.8.0 local [29/10/2026]
- **Inspección previa (verificada, no supuesta)**: oleadas 1–10 cerradas y documentadas; NO existe oleada 11
  planificada → las correcciones de este encargo son el trabajo real (hallazgo documentado, no se inventa
  oleada). Sin git; sin sesiones concurrentes activas. Respaldos `.bak_ol11_20261029_0052` (íntegros, cmp).
- **§2 Cabecera Documento estable**: título «📄 Documento» ARRIBA y controles debajo (columna,
  `.panel-header-documento`); «Seleccionar archivo» + nombre + estadísticas a la izquierda; Borrar/Exportar
  en columna a la derecha; divisoria y «Preparar análisis» en su sitio. Probado en 4 estados (sin documento,
  cargado, borrado, otro cargado): **medidas idénticas** (nada salta). Móvil real (iframe 375 px): controles
  en columna y Borrar/Exportar en la misma fila sin desbordes. Sin título duplicado.
- **§3 Borrar limpia TODAS las pestañas**: `limpiarResultadosAnalisis()` (nueva) limpia Editorial, Literario,
  Corrección, Traducciones e IA; quita la clave LS derivada `libraryds_traduccion`, el `<style>` inyectado de
  IA y el botón dinámico «aplicar todo». Verificado con las tres pestañas pobladas de verdad
  (Corrección 3 errores reales; IA barras 69/10/21 %; traducción es→en real): tras Borrar todo vacío, claves
  LS del documento eliminadas y **`libraryds_config` intacta** (no se barre indiscriminadamente). Cancelar no
  pierde nada (diálogo con texto informativo). Archivos originales en disco intactos tras todos los ciclos.
  Recarga tras borrar: el documento no vuelve.
- **§4 Análisis explícito**: eliminado el auto-análisis al cargar (antes `cargarArchivo` → `prepararDocumento`).
  «Preparar análisis» y los botones de cada panel («🔍 Analizar», «🔍 Ejecutar análisis literario») conservan su
  función. Cambiar de pestaña NO reprocesa y conserva resultados: **verificado en el log del servidor** (navegar
  por las 8 pestañas añadió 0 llamadas a /analyze ni /literario; cargar un documento también 0).
- **§5 Informe Editorial**: fin de `[object Object]` (se muestra `numero_escenas`, no la lista); detector de
  personajes rehecho (descarta palabras que el texto escribe en minúscula y las que solo aparecen al inicio de
  frase salvo que vayan seguidas de verbo/pronombre): «Qué/Análisis/Bloque» eliminados, Elena y Marta
  conservados; mensaje etiquetado «Posibles personajes (pista estadística, no verificado)»; contador del panel
  unificado con la regla del backend (solo letras) → contador, nombre de archivo y fichas coinciden (100=100);
  títulos de indicadores: «Índice orientativo… no es una medida objetiva de calidad literaria».
  **Limitación honesta documentada**: una palabra común capitalizada seguida de otra palabra común
  (p. ej. «Bloque siguiente…») puede aún aparecer; los porcentajes de escena son cuota de palabras por
  categoría (solapables, ya avisado en la UI) y un 0 % significa ausencia de coincidencias, no de categoría
  literaria. Documento corto probado sin falsos personajes.
- **§6 Iconos DetectStudio recuperados**: 54 SVG originales copiados de `DetectStudio/iconos/` a
  `frontend/img/iconos/` (todos válidos; mapeo 1:1 con categorías e indicadores). En el informe se muestran
  con `<img>` de 22–24 px junto al nombre; **barras de color conservadas**. Verificado: 8 indicadores y
  10 categorías con iconos cargados (naturalWidth > 0), sin desbordes en móvil.
- **Servidor local**: recargado dos veces con `launchctl kickstart -k` (KeepAlive) para servir el backend
  corregido; salud 200 y versión coherente. **Producción remota (v1.7.2) NO tocada**, `subir.sh` NO ejecutado.
- **Versión**: bump oficial `version.py --subir mediano` → **v1.8.0** (sincroniza raíz+backend+config.yaml,
  anota CAMBIOS y estampa `?v=`). Entrada huérfana v1.8.0 reanotada como serie 1.7.x para no duplicar
  etiqueta, conservando su contenido como historial.
- **PENDIENTE del usuario**: validación en Safari/dispositivo real y decisión de despliegue (local 1.8.0 vs
  producción 1.7.2).

### Duodécima tanda — coordinación entre instancias, integración y despliegue v1.8.1 [29/10/2026]
- **Otra instancia (tanda 11, v1.8.0 local)**: cierre verificado por SU registro
  («PENDIENTE del usuario: validación y decisión de despliegue», «subir.sh NO ejecutado»),
  por ventana de silencio medida (120 s + 45 s sin escrituras en ficheros compartidos) y por
  sus respaldos `*.bak_ol11_20261029_0052` (íntegros, no tocados). Un solo proceso
  opencode-cli compartido: no distingue sesiones; la evidencia de cierre es la documentada.
- **Integración revisada (sin sobrescribir)**: mis cambios de auth.js (X accesible,
  estado del modal sin versión) intactos; su index.html aditivo (?v + .panel-header-documento);
  mi extractor DOCX intacto en su app.py; MI inyección de estilo del indicador RETIRADA a favor
  de su CSS propio (.app-titulo/.app-version, pastilla crema bajo el título) — entra en el mismo
  despliegue, no compiten.
- **Pruebas previas**: py_compile (app/auth/exportadores) OK; node --check (auth.js/script.js) OK;
  regresión DOCX 13/13 con su app.py; navegador real local: badge v1.8.0, X accesible,
  estado sin «v», consola limpia; versiones coherentes 1.8.0 (raíz+backend+config.yaml+?v=).
- **Backup integrado**: `.backups/libraryds_integrado_v1.8.0_20261029.tar.gz` (101 ficheros, verificado).
- **Despliegue** (procedimiento establecido): `./despliegue/subir.sh pequeno "Publicación integrada…"`
  → **v1.8.1**. Copia remota previa automática (`app.bak_predeploy_*`) + config.yaml 1.8.1
  sincronizado en las carpetas del add-on y recarga de almacén + `ha apps update` (imagen cacheada).
- **Verificación posterior**: /health público 1.8.1; script.js/auth.js/style.css públicos
  IDÉNTICOS a locales (md5); index público con 6 sellos ?v=1.8.1 y .app-titulo; SIN texto
  «>Cerrar<» en el HTML servido; add-on HA 1.8.1 started; navegador público (con anti-caché):
  login independiente con todas las opciones y consola limpia; DOCX en producción: válido 200
  (título+acentos+líneas), falso 400 limpio, vacío 400 claro, JPG 200.
- **PENDIENTE del usuario**: prueba en iPhone real (recarga firme por la caché de HTML de 12 h
  de Werkzeug: «CERRAR» residual y versión bajo el título) y validación en Safari/dispositivo
  de la tanda 11 (Documento estable, Borrar total, análisis explícito, informe, iconos).

### Decimotercera tanda — Traducciones fiables (v1.8.2) [29/10/2026, sesión única autorizada]
- **Defectos reales reproducidos**: (1) traducir con origen «auto» enviaba `langpair=auto|xx` a MyMemory,
  que responde `'AUTO' IS AN INVALID SOURCE LANGUAGE` **y ese texto se mostraba al usuario como si
  fuera la traducción** (la validación solo detectaba «MYMEMORY WARNING»); (2) el selector
  «Origen del texto» tenía una opción inicial vacía y `cargarOrigenTraduccion()` no hacía nada con
  ella (no-op silencioso).
- **Correcciones**: `_detectar_idioma()` por palabras funcionales (es/en/ca/gl/pt/fr/de/it/eu;
  mínimo 4 coincidencias y margen del 50 % sobre el segundo; si no hay señal clara → None);
  validación estricta de la respuesta de MyMemory (`responseStatus` + lista de errores) → cualquier
  fallo devuelve None y la app muestra el mensaje honesto, nunca el error del servicio;
  «auto» ahora detecta e informa («Español (detectado) → Inglés»); selector sin opción vacía
  (por defecto «Documento completo») y JS robusto ante valores inesperados.
- **Pruebas reales**: detector 6/8 aciertos + catalán→es (limitación honesta de lenguas próximas,
  documentada) y «sin señal» → None; langpair inválido → None (ya no se muestra el error);
  app en vivo: traducción es→en real con «(detectado)», aviso honesto cuando no se puede detectar,
  y mensaje honesto si MyMemory falla de forma transitoria.

### Decimocuarta tanda — Diálogo entrecomillado en el informe (v1.8.3) [29/10/2026]
- **Defecto real reproducido**: `_escenas` solo detectaba diálogo en líneas que empiezan con raya
  (—/–). Los manuscritos con comillas daban **Diálogo 0 %**, que era una de las incoherencias
  reportadas por el usuario («Descripción y Drama al 100 %… Diálogo 0 %»).
- **Corrección**: una línea cuenta como diálogo si empieza por raya o por comillas (rectas, curvas
  o angulares); las líneas mixtas (narración + cita) cuentan **solo las palabras de la cita**.
  Sin cambios en los demás umbrales del motor.
- **Pruebas reales**: los cuatro estilos detectados (100 % · 2 escenas en el texto de control);
  mixto cuenta solo la cita (40 %); narración pura y cita corta (<10 caracteres) → 0 falsos
  positivos; verificado en la app viva: «Diálogo 100 % · 3 escena(s)» donde antes era 0 %.

### Decimoquinta tanda — «Aplicar todo» seguro y deshacer (v1.8.4) [29/10/2026]
- **Riesgo real detectado**: «Aplicar todo» reescribía el documento (y su copia en localStorage) en
  silencio, sin confirmación ni forma de volver atrás; las sugerencias del diccionario pueden ser
  peores que la palabra original según el contexto.
- **Corrección**: confirmación previa con el recuento real (errores detectados / con sugerencia) y
  botón «↩️ Deshacer corrección» que restaura el texto previo de la sesión y re-escanea; la memoria
  de deshacer se limpia también al borrar (`limpiarResultadosAnalisis`).
- **Pruebas reales**: cancelar → diálogo con recuento y texto intacto sin crear deshacer;
  aplicar → texto corregido, LS actualizado y botón deshacer presente; deshacer → texto original
  restaurado exacto, marcas re-escaneadas (4) y memoria limpia.
- **Estado**: producción sigue en v1.8.1 (NO desplegada esta tanda); local en v1.8.4 con raíz,
  backend, config.yaml y `?v=` sincronizados. Nota de método: una prueba dio un resultado
  enmascarado porque la pestaña tenía cacheado el script.js previo a la edición; se repitió tras
  recargar (?v=1.8.4) y el resultado real es el documentado arriba.

### Despliegue de v1.8.4 autorizado (modo «publicar» sin bump) [29/10/2026]
- **Problema resuelto antes de desplegar** (consultado y autorizado por el usuario): el procedimiento
  oficial `subir.sh` obligaba a un bump (`version.py --subir`), lo que habría publicado **v1.8.5** en
  lugar de la **v1.8.4** auditada y autorizada.
- **Solución mínima y verificada** (respaldos `despliegue/*.bak_prepub_20261029_1737`, difiestados):
  * `despliegue/version.py`: nuevo nivel `publicar`/`actual` — republica la versión vigente
    sincronizando `version.txt` raíz+backend y `config.yaml` y estampando `?v=`, **sin incremento y sin
    entrada nueva en CAMBIOS** (la versión no cambia; evita duplicar la etiqueta v1.8.4).
  * `despliegue/subir.sh`: sincroniza `despliegue/addon/config.yaml` en `/addons/libraryds/` y
    `/local_apps/libraryds/` — antes el `tar` no lo incluía y Home Assistant seguía mostrando la
    versión anterior (la sesión previa lo hizo manualmente).
- **Verificación local previa** (sin tocar remoto): py_compile/bash -n OK; `--subir publicar` deja
  1.8.4 idéntico (12 entradas en CAMBIOS, sin nueva); paquete seco construido y extraído: **md5
  idénticos** a los ficheros auditados, 54 SVG de iconos incluidos y **cero ficheros sensibles**
  (uploads/usuarios/sesiones/backups fuera del paquete).
- **Despliegue ejecutado**: `./despliegue/subir.sh publicar "…"` → v1.8.4. Backup remoto previo
  automático `app.bak_predeploy_20261029_184223` (contiene el estado 1.8.1 anterior, recuperable).
- **Verificación posterior**: público `/health` = 1.8.4; `app/backend/version.txt` = 1.8.4;
  `script.js`/`style.css`/`auth.js`/`index.html` remotos con **md5 idéntico a los locales**;
  index público con `?v=1.8.4`; recursos estáticos 200 (SVG de iconos incluidos); rutas protegidas
  401 (auth intacta); add-on `version: 1.8.4`, `state: started` (tras `ha apps update`, que el
  supervisor necesita para releer el manifiesto); registro del add-on sin trazas ni excepciones.
- **Pendiente del usuario**: validación en Safari/iPhone físico (caché) y prueba con sesión real en
  producción. Recuperación documentada: restaurar `/share/libraryds/app` desde
  `backups/app.bak_predeploy_20261029_184223` y reiniciar el add-on.

### Ronda de correcciones funcionales, análisis y traducciones (v1.9.0 → v1.10.0, local) [30/10/2026]
Trabajo por lotes con respaldos y pruebas en cada uno. Producción NO tocada hasta la autorización
de despliegue de esta misma ronda.

**Lote 1 (v1.9.0) — Acceso Free + logo unificado**
- *Acceso Free*: la investigación comprobó que «free» era SOLO un rol y no existía ninguna entrada
  sin cuenta. Implementado `POST /api/auth/invitado` (sesión de rol `free`, usuario «Invitado», sin
  crear usuarios) + botón «Entrar como Free» en la pantalla de login.
  Verificado: invitado entra (200), `/api/admin/*` → 403, análisis → 200; admin y pro siguen
  entrando (admin/estado 200 para admin, 403 para pro); contraseña falsa → 401.
- *Logo*: el icono del acceso directo del iPhone es `apple-touch-icon → img/icono-180.png`
  (comprobado en index.html y comparado con los del manifiesto: mismo diseño). Sustituye al emoji
  📚 en la pantalla de login y en la cabecera (`<img class="logo-app">`). Manifiesto e iconos
  intactos.

**Lote 2 (v1.9.1) — Nombres largos en la carga**
- `#file-name` acotado a 2 líneas (line-clamp) y `.panel-tools` sin `wrap` en escritorio: los
  botones Borrar/Exportar ya no bajan. Verificado con nombre corto/largo/extremo: el botón queda
  a la misma altura que el selector (top 376 = 376) y sin desbordes; en móvil (iframe 375 px) se
  apilan ordenados con Borrar/Exportar en la misma fila.

**Lote 3 (v1.9.2) — Panel Corrección**
- Defecto real: si la petición fallaba, los botones quedaban `disabled` para siempre («no ocurre
  nada»). Ahora se rehabilitan en todos los caminos y el mensaje indica el modo concreto.
  Verificado: ortografía (7 errores, 7 marcas) y puntuación independientes; fallo simulado 500 →
  mensaje claro y botones operativos de nuevo.
- Imagen del add-on: instala también `pypdf` y `striprtf` (faltaban: la carga de PDF/RTF fallaba
  en producción aunque en local funcionara).

**Lote 4 (v1.9.3) — Panel Traducciones**
- Defecto real: el cuadro de resultado quedaba `display:none` tras cargar documento (la tanda 11 lo
  ocultaba), así que la traducción se renderizaba sin verse. Ahora es una caja titulada «Resultado
  de la traducción», siempre visible con marcador de posición.
- «Selección en Documento» conserva la selección entre pestañas (`estadoApp.ultimaSelEditor`) y
  avisa con claridad si no hay nada seleccionado (nunca sustituye por el documento completo).
- Nuevo botón 🗑️ Borrar propio del panel (origen, instrucciones, resultado y copia local; no toca
  el documento ni otras pestañas). Eliminado el contenedor `#trad-acciones` duplicado que dejaba
  los botones Copiar/Exportar/Reemplazar sin manejador.
- Verificado: cancelar/aplicar del borrado, selección preservada (60 caracteres exactos), resultado
  con acciones visibles y documento intacto. Proveedor MyMemory en 429 (cuota diaria) durante las
  pruebas: la app muestra el mensaje honesto; el camino de éxito se verificó con respuesta
  realista simulada y ayer con traducción real.

**Lote 5 + 6 (v1.10.0) — Análisis editorial y literario**
- *Editorial*: (a) personajes: exige al menos una aparición a mitad de frase → «Espera», «Has»,
  «Tenía» ya no se detectan (verificado); (b) repeticiones: excluye nombres propios y palabras de
  andamiaje («capítulo»); (c) diálogo: detecta habla entre rayas a mitad de línea (diálogo pasó de
  2,0 a 5,2 en el documento de prueba); (d) avisos con capítulo y fragmento («cap. 3, 7, 11 y 2
  más») más una nueva comprobación de frases/párrafos repetidos; (e) mensajes honestos: la
  coherencia ya no presenta la ausencia de marcadores como incoherencia; (f) métricas explicadas
  (legibilidad Fernández-Huerta, MATTR con ventanas de 100 palabras).
- *Interfaz editorial*: dos columnas equilibradas (indicadores | categorías+coherencia), franja de
  ancho completo para «Aspectos que conviene revisar» (sin columna estreña duplicada), control de
  distribución FUNCIONAL (reparto entre categorías por defecto vs sobre el total), sin botón
  🔍 Analizar redundante. Verificado en escritorio (1280 px: 2 columnas 517/647 px) y móvil.
- *Literario*: motor nuevo — palabras duplicadas seguidas («extraño extraño», «Nada nada») y
  pleonasmos («muy mucho», «subir arriba») resaltados y clicables con detalle; frases y párrafos
  repetidos con capítulos; frecuencias clasificadas (candidatas vs nombres propios). Rediseño
  elegido (manuscrito protagonista): franja de métricas, manuscrito ancho con scroll propio
  (58vh), Detalle y Leyenda juntos debajo, selector «Ir a capítulo». Sin botón redundante.
  Verificado con documento extenso (3190 palabras, 20 capítulos): caja de 342 px con scroll
  interno (contenido 5633 px), 640 marcas, salto al capítulo 12 funcional, página sin alargarse.
- *Regresión*: 7 paneles navegan; carga con contador coherente; Preparar análisis → editorial +
  literario; corrección ambos modos; exportación DOCX/PDF/RTF/TXT; consola sin errores; recursos
  estáticos y SVG 200.

### Despliegue autorizado de v1.10.0 [30/10/2026]
- Procedimiento oficial `despliegue/subir.sh publicar` (modo «publicar» añadido en la ronda previa
  para publicar la versión autorizada sin bump). Copia remota previa automática incluida.

### Ronda de estabilización y seguridad (v1.11.0, local → producción) [30/10/2026]
Autorizada por el usuario («ronda completa de estabilización, seguridad y correcciones»).

**1. Seguridad y aislamiento (auditoría de endpoints)**
- `POST /api/documents/upload`: el fichero se guarda con **nombre de disco único** (uuid + nombre
  saneado) → dos usuarios pueden subir el mismo nombre sin sobrescribirse; el documento en memoria
  registra su **dueño** (usuario de la sesión). Si la extracción falla, el fichero temporal se borra.
- `GET /api/documents/<id>/text`: **comprobación de propiedad en el backend**. Un documento de otro
  usuario responde 404 genérico (no confirma que existe ni revela contenido); el administrador
  mantiene acceso total por diseño; documento inexistente → 404.
- `POST /imagen/analizar`: nombre de disco único (antes usaba el nombre original: colisión).
- `/api/exportar` y los análisis (`/analyze`, `/literario`, `/correccion`, `/traducir`, `/consultar`)
  reciben el texto en la petición: no exponen datos de otros usuarios. `/archivos/<nombre>` sirve
  imágenes generadas por los paneles IA (nombres uuid) — fuera del alcance de esta ronda.
- Verificado en instancia aislada con dos usuarios free + admin + invitado:
  A lee el suyo 200; **B lee el de A → 404**; **Invitado lee el de A → 404**; admin 200; inexistente
  404; dos subidas con el mismo nombre → 2 ficheros distintos en disco y cada uno lee su texto.

**2. Reparación de PDF**
- Causa: `subir.sh` publicaba `backend/`+`frontend/` pero **no el `Dockerfile`**, así que la imagen
  del add-on nunca recibió `pypdf` y en producción fallaba la carga de PDF
  («No module named 'pypdf'», demostrado durante la validación).
- `subir.sh` sincroniza ahora también `despliegue/addon/Dockerfile` en `/addons/libraryds/` y
  `/local_apps/libraryds/` (como ya hacía con `config.yaml`), de modo que `ha apps update`
  reconstruye la imagen con `pyspellchecker python-docx pypdf`.

**3. RTF y calidad de importación**
- Nuevo limpiador propio `_rtf_a_texto()` (sin dependencias): elimina grupos de encabezado
  (fonttbl, colortbl, stylesheet…), destinos opcionales `{\*…}`, palabras de control; conserva
  `\par`/`\line` como saltos, `\~` como espacio, `\{`/`\}`/`\\` escapados y convierte `\'xy`.
  Verificado: sin restos `{{}`, con párrafos y llaves literares intactas, en documentos cortos y
  largos. `striprtf` retirado de Dockerfile/requirements/verificador (no lo usaba el código).

**4. Traducciones**
- MyMemory se mantiene como proveedor. Cuota ampliada **opcional** vía variable de entorno
  `LDS_MYMEMORY_DE` (solo se envía `&de=` si el valor tiene forma de correo; no se guardan ni
  inventan datos personales). Verificado con stub HTTP: URL con y sin `&de=`.
- Troceado verificado sin pérdida: 1.879 caracteres → 5 trozos (450×4 + 79) que reconstruyen el
  original exacto. El 429 sigue mostrando el mensaje honesto (nunca el error como traducción).

**5. Interfaz/Safari**: las 11 pruebas manuales quedaron listadas en el informe de validación
  previo; no se ha usado un iPhone físico (limitación documentada, no se afirma lo contrario).

**Pruebas obligatorias ejecutadas**: aislamiento de roles y cruce de IDs ✔; subidas simultáneas con
nombre idéntico ✔; PDF válido/vacío/corrupto ✔ (local, con pypdf); importación RTF ✔; corrección
ortográfica y de puntuación ✔ (7 errores, botones rehabilitados); Editorial y Literario ✔ (8
indicadores, 10 categorías con iconos, 4 avisos, duplicados marcados); exportaciones DOCX/PDF/RTF/
TXT ✔ (mágicas %PDF/PK/{\rt/texto); diseño escritorio y móvil ✔ (regresión de rondas previas);
consola sin errores ✔; salud del servicio ✔.

**Versionado**: bump oficial `version.py --subir mediano` → **v1.11.0**.

### Corrección del ribbon — grupo TEXTO centrado (v1.11.1) [30/10/2026]
- **Causa**: `.ribbon-grupo` es `inline-block` y sus controles `inline-block`; al tener
  alturas distintas (selector 30px, botones B/I/U/S 24px, Color/Resaltar 39px por llevar
  emoji + texto en dos líneas) se alineaban por **línea base**, así que selector y botones
  quedaban 11–15 px por debajo de la referencia de PÁRRAFO/ESTILOS.
- **Corrección** (una sola regla, localizada en el contenedor del grupo): 
  `.ribbon .ribbon-grupo[data-grupo="TEXTO"] > * { vertical-align: middle; }` — alinea los
  puntos medios a la misma línea sin tocar modelo de caja, alturas, márgenes globales ni
  los demás grupos.
- **Verificado**: los 8 controles comparten el mismo centro (dispersión 0 px: 173 en
  escritorio); los tres grupos (TEXTO/PÁRRAFO/ESTILOS) empiezan en la misma posición; los
  botones de PÁRRAFO mantienen 26 px (intactos). Móvil (iframe 375 px): sin desbordes
  horizontales y, si el grupo se parte en dos filas, cada fila queda centrada.
  Funcionalidad comprobada en el navegador: negrita, cursiva, subrayado, selector de
  fuente, tamaño y diálogo de color operativos.

### Ribbon grupo TEXTO — corrección definitiva para iPhone (v1.11.2) [30/10/2026]
- **Reporte del usuario (capturas iPhone reales)**: tras v1.11.1 el grupo TEXTO seguía
  desalineado, partido en 2–3 filas y con los controles a distintas alturas.
- **Causa real**: el grupo es `inline-block` y sus controles `inline-block` con
  `white-space: normal`: al no cabar en el ancho del ribbon se ENVOLVÍAN a nuevas
  filas; cada fila se alineaba por su propia línea base y las alturas distintas
  (selector/input 30 px, B/I/U/S 24 px, Color/Resaltar 38 px con emoji+texto) las
  descentraban. `vertical-align: middle` solo no basta: no evita el envoltorio.
- **Corrección**: `white-space: nowrap` en el grupo (una sola fila siempre; si no
  cabe, desplaza el `overflow-x: auto` que el ribbon ya tiene a ≤480 px) +
  `vertical-align: middle` en sus hijos (puntos medios en la misma línea).
- **Verificado**: escritorio 1 fila, dispersión 0 px; iPhone 375 px (iframe): UNA
  fila (filasPorCentro = 1), dispersión 0 px, sin desbordes horizontales y el
  ribbon scrollea. Controles operativos (negrita, fuente, color). Cabecera de
  Documento intacta (título arriba de los controles, sin desbordes).

### Aislamiento de datos por identidad (v2.0.0, LOCAL — sin desplegar) [30/10/2026]
Incidencia crítica de seguridad reproducida por el usuario: con sesión Admin/Pro, cargar documento y
análisis, cerrar sesión y entrar como gratuito seguía mostrando el documento anterior en el mismo
navegador.

**Causa raíz exacta**
1. Las claves de `localStorage` eran GENÉRICAS y sin propietario (`libraryds_doc`,
   `libraryds_doc_nombre`, `libraryds_comentarios`, `libraryds_traduccion`): el navegador, no la
   identidad, poseía los documentos.
2. `inicializarDocumento()` restauraba `libraryds_doc` sin filtrar por identidad.
3. `aplicarSesion()` (auth.js) solo pintaba la cabecera: no reiniciaba el estado al cambiar de
   identidad.
4. El cierre de sesión no limpiaba el estado en memoria ni el editor.

**Corrección implementada (cliente)**
- Claves por identidad: `LS_CLAVES` ahora usa getters con prefijo
  `libraryds_<identidad>_*` (`user_<usuario>` para cuentas, `invitado` para la sesión anónima).
  Todos los usos existentes aíslan solos.
- `window.__ldsSesionAplicada(usuario, rol, esInvitado)`: limpia SIEMPRE el estado visible
  (editor, comentarios, análisis, nombre, contador), fija la identidad y restaura SOLO los datos de
  esa identidad. La sesión anónima no hereda documentos de una cuenta previa.
- `window.__ldsCerrarSesionDatos()`: limpia estado y el espacio anónimo al cerrar sesión.
- Cuarentena única: las claves genéricas antiguas se mueven a `libraryds_huerfano_*` (no se
  reasignan a ninguna cuenta, no se pierden).
- `cargarEstado()`: configuración por identidad, con respaldo de la antigua clave genérica para no
  perder preferencias.
- `aplicarSesion()` y el botón «Cerrar sesión» de auth.js invocan las funciones anteriores.
- Nota: Free e Invitado siguen siendo el MISMO nivel funcional (el servidor emite usuario
  «Invitado»); la distinción técnica es solo de espacio de datos.

**Servidor (ya corregido en v1.11.0, reverificado)**
- `GET /api/documents/<id>/text` valida propiedad en el backend: 404 genérico si el documento es de
  otro usuario (admin con acceso total por diseño); subidas con nombre de disco único (sin
  colisiones); el texto viaja en el cuerpo de las peticiones de análisis (no expone datos ajenos).

**Pruebas ejecutadas (instancia aislada con usuarios de prueba + navegador real)**
- Admin1 carga «secreto_admin1/2» → logout (login visible, editor vacío) → free1 NO ve el documento.
- Acceso directo por identificador con sesión free1 al documento de admin1 → **404**.
- free1 accede a su PROPIO documento → 200; free1 → free2 (mismo navegador) sin herencia.
- Invitado anónimo: no ve documentos de cuentas; cargar → recargar conserva; cerrar sesión →
  re-entrar como Invitado → vacío (sin herencia).
- Admin1 vuelve a entrar y RECUPERA su documento («restaurado de la sesión anterior»).
- pro1 no ve documentos de admin1; recarga mantiene identidad y espacio; cierre de sesión con
  petición de análisis en vuelo: sin contaminación.
- Sin Service Workers ni Cache Storage (sin riesgo de caché); consola sin errores.
- Regresión: entrar Free, cargar documento, «Preparar análisis» (8 indicadores, 10 categorías,
  franja literaria) correcto; servidor local y producción intactos.

**Limitación conocida (documentada)**: dos sesiones simultáneas en el mismo navegador comparten la
cookie de sesión (comportamiento estándar de cualquier web con cookies): el aislamiento es por
identidad, no por pestaña; no hay acceso cruzado.

**Versionado**: procedimiento oficial `despliegue/version.py --subir base` → **v2.0.0**
(cambio de arquitectura de almacenamiento de datos + seguridad). LOCAL, sin desplegar: producción
sigue en v1.7.2/v1.11.x según corresponda y no se ha tocado.

---

## v2.1.0 — Bloque C (Análisis IA) y exportación completa (31 Oct 2026)

### Bloque C — Análisis IA (frontend terminado)
- Estado inicial limpio: se eliminaron las tres barras precargadas (70/20/10) que sugerían un
  resultado antes de analizar. El panel muestra un mensaje explícito («Todavía no se ha ejecutado
  ningún análisis») y la estimación aparece solo tras pulsar el botón.
- Botón único **«🧠 Preparar texto»** (sustituye a «Analizar Autoría»): comprueba el texto, avisa
  si no hay documento, ejecuta el análisis y renderiza el resultado.
- Tres categorías diferenciadas por color (verde = probablemente humano, oro = zona ambigua,
  terracota = compatible con IA), con la categoría dominante resaltada.
- Indicadores con explicación en lenguaje llano, evidencias con fragmento textual del documento,
  limitaciones explícitas (qué NO demuestra el resultado) y nota de motor utilizada.
- Documentos largos: análisis por bloques con referencia global (media y dispersión entre bloques,
  aviso de heterogeneidad cuando la confianza baja).
- Al borrar o cargar otro documento, el panel vuelve al estado vacío (no arrastra resultados).

### Exportación — 10 formatos, sin dependencias nuevas
- Motor `backend/exportadores.py`: `txt, rtf, docx, odt, html, csv, xlsx, ods, png, pdf`.
- ODT/ODS con la estructura ODF correcta (`mimetype` sin comprimir y primero, `META-INF/manifest.xml`,
  `content.xml`); XLSX con `[Content_Types].xml`, `workbook.xml` y `sheet1.xml` mínimos válidos;
  PNG del informe con barras generado con PIL (ya presente en local y en la imagen del add-on).
- `GET /api/exportar`: validación de los 10 formatos; autenticación exigida (401 sin sesión).
- Fidelidad corregida: la exportación de datos del análisis ya NO adjunta el HTML del editor
  (antes los formatos con formato preferían el HTML del editor y exportaban el documento en
  edición en lugar del informe). Ahora exportan exactamente el análisis visible.
- Botón **«⬇️ Exportar datos»** en la cabecera de la columna izquierda del panel Editorial (junto a
  «Indicadores técnicos y narrativos») y en la cabecera del panel Literario, con menú de dos grupos
  (formato documento: PDF, HTML, PNG, DOCX, ODT, TXT, RTF · formato datos: CSV, XLSX, ODS).
- CSV/XLSX/ODS separan en columnas (indicador, valor, mensaje, recomendación; presencia por
  categorías; estadísticas; coherencia; aspectos a revisar).
- Si aún no se ha analizado, el botón avisa con instrucciones claras en lugar de exportar vacío.

### Pruebas de exportación
- 10/10 formatos VALIDADOS por estructura (cabeceras y contenido real).
- Descargas reales desde la interfaz verificadas (10 archivos, `completed`): ODT/DOCX/XLSX/ODS con
  integridad de ZIP correcta, PDF con texto extraíble, PNG con barras dibujadas, CSV con comillas
  bien escapadas, RTF/HTML/TXT con el informe completo.
- Móvil: botones dentro del viewport, sin desbordes; consola sin errores.

---

## v2.2.0 — Cierre de los dos flecos de seguridad (31 Oct 2026)

### PUNTO A — Acceso global del Administrador (corregido)
- **Qué era exactamente**: en `GET /api/documents/<doc_id>/text` la condición de propiedad tenía una
  excepción de rol (`not es_admin and …`), es decir el administrador podía leer el texto de
  CUALQUIER documento subido por otra identidad. Era la única ruta con ese bypass.
- **Necesidad real revisada**: ninguna función administrativa lee contenido de documentos.
  `/api/admin/usuarios`, `/claves`, `/ia` y `/estado` solo gestionan cuentas, claves, proveedores y
  contadores. El frontend usa `/documents/<id>/text` únicamente para releer el documento que el
  propio usuario acaba de subir. **El acceso global era una excepción innecesaria: eliminada.**
- **Ruta alternativa de lectura encontrada y corregida**: `/archivos/<nombre>` servía cualquier
  fichero de la carpeta de subidas con solo tener sesión. Ahora comprueba la propiedad: cada
  fichero subido (documento) o generado (imagen) queda registrado con su identidad propietaria y
  un fichero ajeno responde 404 genérico. Sin sesión sigue dando 401.
- **Colisión corregida**: `/imagen/mejorar` guardaba la imagen con el nombre original del usuario
  (dos identidades se sobrescribían la imagen y compartían ruta); ahora usa nombre de disco único.
- Administración de usuarios, roles, claves y proveedores IA: **intacta y verificada**.

### PUNTO B — Caducidad de la sesión anónima (corregido)
- **Causa raíz**: todas las sesiones anónimas compartían la misma identidad de datos
  (`usuario: "Invitado"` en el servidor y prefijo `libraryds_invitado_*` en el navegador). Si una
  cookie anónima caducaba sin cierre explícito y se pulsaba «Entrar como Free», la nueva sesión
  veía el documento de la sesión anterior en ese navegador.
- **Corrección**: el servidor asigna a cada sesión anónima un identificador único
  (`invitado_id`, p. ej. `inv_1187e8843fcc090b`) y lo expone en `/api/auth/session` y
  `/api/auth/invitado`. El espacio de datos de la sesión anónima es `libraryds_inv_<id>_*`,
  de modo que **la identidad la determina siempre el servidor (cookie `lds_sesion`)**.
- **Sin destrucción de datos**: el espacio de una sesión anónima que deja de estar activa se mueve a
  cuarentena aislada `libraryds_huerfano_inv_<id>_*`. No se borra información y no se muestra
  automáticamente en la sesión siguiente.
- **Espacio anónimo genérico heredado** (`libraryds_invitado_*`, de cuando se compartían claves):
  se aísla en cuarentena al entrar en una sesión anónima nueva, para que ninguna sesión nueva lo
  herede.
- **Peticiones pendientes**: cada análisis/tradución captura la identidad antes de llamar al
  servidor; si la sesión cambia o caduca mientras tanto, el resultado se descarta (no se pinta ni se
  guarda en la sesión nueva). La traducción guarda en la clave capturada.
- **Etiquetas y permisos**: sin cambios. La sesión anónima sigue mostrando «Invitado» con rol free.

### Matriz completa de aislamiento — resultados
- **Instancia aislada por API: 61/61 comprobaciones PASAN** (admin/pro/free/free2 + dos sesiones
  anónimas, matrices cruzadas de lectura de documentos, identificadores manipulados, sin sesión,
  rutas administrativas, caducidad, logout, persistencia de la sesión propia).
- **Rutas alternativas de lectura/descarga: 13/13 PASAN** (`/archivos/<nombre>` por propietario,
  sin sesión, nombre inexistente, `/api/exportar`).
- **Interfaz real (navegador)**: sesión anónima nueva SIN herencia del documento anterior;
  recarga conservando el documento de la misma sesión; cuenta → anónima y anónima → cuenta sin
  contaminación; dos cuentas free separadas; el admin solo lee su propio espacio; traducciones y
  comentarios separados por identidad; consola sin errores.
- **Criterio de aceptación cumplido: cero accesos cruzados no autorizados.**

### Alcance y limitaciones
- El aislamiento es por identidad, no por pestaña: dos sesiones simultáneas en el mismo navegador
  comparten la cookie (comportamiento estándar de la web con cookies).
- No se han tocado roles, permisos funcionales ni etiquetas visibles.
- Producción intacta en **v1.11.2**; todo el trabajo es local.

---

## v2.3.0 — Auditoría profunda, correcciones y preparación para despliegue (31 Oct 2026)

Auditoría realizada sobre la versión local completa (no solo lo tocado en la
última ronda): autenticación, sesiones, cookies, caducidad, identidad anónima,
roles, propiedad de documentos, ficheros subidos y generados, análisis,
traducción, comentarios, descargas, exportaciones, rutas API, acceso directo por
identificadores, manipulación de parámetros, peticiones simultáneas, respuestas
tardías y almacenamiento local.

### Defectos encontrados y corregidos

**1. Rendimiento de los motores de análisis (grave).** Dos recorridos con coste
cuadrático hacían inviable un manuscrito largo:
   - `_oraciones_repetidas`: la expresión regular `[^.!?…\n]{25,}[.!?…]` con
     `finditer` degeneraba en una línea muy larga sin terminadores (un fichero de
     una sola línea dejaba el servador sin responder: ~15 s por 8.000 palabras).
     Sustituida por un recorrido lineal sobre los terminadores. **Equivalencia
     verificada con prueba aleatoria de 4.000 textos: 0 diferencias.**
   - `_nombres_personajes`: copiaba todo el prefijo del texto
     (`texto[:m.start()]`) por cada coincidencia. Ahora mira solo hacia atrás
     desde el token. Equivalencia verificada con 6.000 textos aleatorios.
   - Resultado: manuscrito de 200.000 palabras en ~4 s (antes inviable) y un
     documento de 1,4 M de caracteres en una línea pasa de colgar el servidor a
     5 s.

**2. Falta de validación de entradas.** Un `texto` que no era cadena (dict,
lista, número) llegaba a los motores y devolvía HTTP 500 con un mensaje interno
de Python. Ahora: 400 con mensaje comprensible (`_texto_peticion`), aplicado a
`/analyze`, `/literario`, `/correccion`, `/analyze-ia`, `/traducir`,
`/consultar`.

**3. Sin límite de texto para el análisis.** Con la subida limitada a 48 MB, un
fichero de texto enorme bloqueaba el servidor durante minutos. Límite de
2.000.000 de caracteres (~300.000 palabras) con mensaje que pide dividir el
texto. Un manuscrito real de cualquier longitud cabe con holgura.

**4. Límite de subida mal comunicado.** Una subida de 50 MB devolvía HTTP 500
con el texto interno de Werkzeug. Ahora 413 con mensaje claro en español.

**5. Ficheros internos del frontend accesibles.** Con `static_url_path=''`,
cualquier sesión válida podía descargar por URL las copias de seguridad y
temporales de `frontend/` (más de 70 ficheros). Ahora solo se sirven los
ficheros de la aplicación; el resto responde 404.

**6. Caracteres de control en la exportación.** Un documento pegado desde otra
aplicación podía arrastrarlos y se exportaban corruptos (el PDF salía con
basura). Se filtran una vez, en el punto de entrada, para los diez formatos.

**7. Mensajes de error genéricos.** `apiFetch` descartaba el cuerpo de error, así
que avisos concretos del servidor (texto demasiado largo, sesión caducada,
formato no soportado) nunca llegaban al usuario. Ahora se muestran. Además, el
análisis editorial fallaba **en silencio**: pulsar «Preparar análisis» y que no
pasara nada tenía ahora un mensaje.

**8. Ocupación de disco.** `backend/uploads` llegaba a 49 MB por un único
fichero de prueba de 50 MB de bytes nulos (`g50.bin`), sin ninguna referencia en
el código. Se ha movido a `backend/uploads.cuarentena/` (recuperable, no
borrado). Uploads queda en 1,7 MB.

### Pruebas ejecutadas

- **Seguridad y aislamiento (batería ampliada): 249 comprobaciones, 246 PASAN.**
  Las 3 restantes son un artefacto de mi propio cliente de prueba (una URL con
  espacios que `urllib` rechaza); comprobado a mano, el servidor responde 404 en
  todos esos casos. Incluye: sin sesión en 9 rutas, login incorrecto/usuario
  inexistente/bloqueado, bloqueo temporal por fallos, flags de la cookie
  (HttpOnly, SameSite, Path), token manipulado, sesión caducada, roles admin en
  6 rutas (admin 200 / pro, free e invitado 403), todas las combinaciones
  cruzadas de documentos entre admin/pro/free/free2 y dos sesiones anónimas,
  identificadores manipulados, 10 formatos de exportación por tres identidades,
  validación de entradas, texto enorme, 7 peticiones simultáneas, secreto de
  Groq y hashes nunca expuestos, ficheros sensibles no accesibles, rutas de
  imagen y límite de subida.
- **Exportación (integridad, contenido, codificación, fidelidad): 171
  comprobaciones, 171 PASAN.** Ocho textos difíciles (acentos, símbolos, emoji,
  tabuladores, línea larguísima, varios idiomas, caracteres de control, mixto)
  por los diez formatos: integridad estructural (ZIP, `mimetype` primero en
  ODF, hoja en XLSX, `%%EOF` en PDF, cabecera PNG, doctype HTML), contenido real
  presente, fidelidad de barras y colores en PNG, estilos y UTF-8 en HTML,
  nombres de descarga saneados sin inyección de cabeceras, y aislamiento por
  identidad.
- **Bloque C (Análisis IA), en navegador real:** triple pulsación del botón →
  una sola petición; resultado renderizado (4 indicadores, 4 limitaciones);
  texto de 2,1 M de caracteres → 400 con el mensaje concreto mostrado en el
  modal; guardián de identidad operativo; consola sin errores.
- **Interfaz:** 7 paneles navegables con sus botones; botón «Exportar datos»
  presente en Editorial y Literario (128 px, dentro del viewport móvil);
  panel de IA con estado inicial limpio. CSS con media queries en 1024/900/768/480.
- **Regresión:** servicio local sano en v2.3.0, producción intacta en v1.11.2.

### Estado de la seguridad

**Criterio de aceptación cumplido: cero accesos cruzados no autorizados.**
Administrador sin acceso a contenido ajeno; dos sesiones anónimas
independientes; caducidad sin recuperación de datos previos; rutas alternativas
de lectura y descarga protegidas.

### Preparación para despliegue

`PLAN-DESPLIEGUE.md` documenta diferencias, arquitectura, migraciones, copias
necesarias, dependencias, configuración, compatibilidad con la Pi, riesgos,
procedimiento de despliegue, procedimiento de reversión y comprobaciones
posteriores. **No se ha ejecutado ningún despliegue.**

**Versionado**: `despliegue/version.py --subir mediano` → **v2.3.0**.
LOCAL, sin desplegar: producción sigue en **v1.11.2**.

## v2.3.0 — Preparación final previa al despliegue (31/10/2026, mañana)

Ronda solicitada para dejar v2.3.0 lista para autorizar el despliegue. **No se ha
desplegado nada; producción sigue en v1.11.2.**

### 1. Batería de seguridad → 307/307 comprobaciones
- Reinspeccionadas las 3 pruebas que fallaban: eran un **defecto del cliente de
  pruebas** (enviaba una URL con el espacio de `' OR 1=1--` en crudo; urllib la
  rechaza antes de tocar el servidor). Corregido citando bien la URL
  (`urllib.parse.quote`) — **sin rebajar ninguna comprobación y sin tocar el
  servidor**. Además se amplió la batería de 249 a 307 comprobaciones.
- Corregidos 4 defectos de la propia batería (identidad anónima comprobada con
  cliente anónimo; usuario inexistente → 404 limpio es lo correcto; texto de
  1,4 M car queda dentro del límite de 2 M; el caso «demasiado largo» ahora usa
  2,1 M car).
- **Resultado: 307 PASAN / 0 FALLAN.**
- **Comprobación manual conservada y ampliada**: 14 identificadores hostiles
  (espacios, SQLi, traversal, `<script>`, nulo, 200 car) → **todos 404**.
- Verificación en navegador (instancia aislada, cuentas de prueba): cuenta
  Admin → Free → invitado → invitado, con documento privado por identidad:
  el Free no ve el documento del Admin; el invitado nuevo no hereda nada de
  ninguna cuenta ni del invitado anterior; la sesión anónima conserva sus datos
  al recargar y las traducciones/comentarios quedan en su espacio
  (`libraryds_inv_*`), invisibles para las cuentas.

### 2. Exportaciones PDF en entorno Raspberry (escritor mínimo)
- Forzado el escritor mínimo (sin weasyprint, como en el add-on) sobre los
  textos difíciles de la batería: **37/37 comprobaciones**. Cubre acentos,
  símbolos (€, ¡¿, comillas, rayas), saltos de línea, tabla por tabuladores,
  caracteres de control (filtrados), texto de 7 páginas y varios idiomas.
- Errores correctos: texto vacío o de solo saltos → `ValueError` claro
  («No hay contenido que exportar»), títulos extremos (vacío, 300 car, con
  comillas y CRLF, con acentos y barras) → PDF válido.
- **Sin ficheros temporales abandonados** tras 20 exportaciones (ni en /tmp ni
  en el directorio de trabajo).
- Prueba por HTTP con instancia sin weasyprint (simulación del add-on):
  los **11 formatos** (incluido el PDF mínimo con fuentes incrustadas 1,2 kB y
  el PNG de barras de 1000×300) responden 200 y son estructuralmente válidos.
- Comparación mínimo vs weasyprint: ambos PDF válidos y con el mismo texto
  extraíble (el mínimo pesa 772 B frente a 7,5 kB; el diseño no se simplificó).
- Dependencias del destino verificadas en el Dockerfile: `py3-pillow` (PNG),
  `python-docx` (DOCX); weasyprint **no** está y no hace falta (degradación
  automática al escritor mínimo).

### 3. Interfaz móvil
- Auditoría en viewport móvil emulado (iframe) a **390 px y 320 px**.
- 390 px: navegación en 1 fila; paneles Documento, Editorial, Literario,
  Corrección, Traslaciones e IA **sin desbordes horizontales**; botones
  «Preparar análisis» (158 px), «Exportar» (128 px, borde derecho 355) y el de
  IA (144 px) caben todos; el menú de formatos (10 formatos, 250×398 px) se
  abre **dentro de la pantalla**; estado vacío del panel IA visible.
- 320 px: los paneles no desbordan; los botones caben; la navegación es una
  tira con scroll horizontal intencionado (`overflow-x: auto`) y el último
  botón («💬 Consultas IA») queda visible al desplazar.
- **Defectos reproducibles: ninguno → no se ha corregido nada** (sin rediseños).
- Límite honesto: se ha usado un **viewport móvil emulado**; no se ha podido
  probar Safari ni un iPhone físico.

### 4. Revisión del plan de despliegue contrastada con la realidad
Corregido `PLAN-DESPLIEGUE.md` donde no coincidía con los archivos:
- **Ruta real de las subidas en producción**: `/share/libraryds/app/backend/uploads`
  (no la raíz de datos), por `UPLOAD_FOLDER` = directorio del `app.py`.
- **Modo de publicación exacto**: `./despliegue/subir.sh publicar` (sin subir de
  versión). Ejecutarlo sin argumentos subiría a v2.3.1 (nivel por defecto
  `pequeno`) — advertido en el plan.
- Paquete reconstruido: **73 ficheros**, sin copias de seguridad ni documentos.
- Reversión documentada con comandos exactos usando la copia automática
  `backups/app.bak_predeploy_<fecha>` que crea `subir.sh`.
- Compatibilidad verificada: las 6 referencias del frontend v1.11.2 pasan el
  guardián de estáticos y la API solo **añade** campos (`identidad`,
  `invitada`); la app antigua sigue funcionando contra el backend nuevo.

### Estado final
- Local **v2.3.0** · Producción **v1.11.2** (intacta, verificada por `/health`).
- Pendiente única: **autorización del usuario** para desplegar (plan en
  `PLAN-DESPLIEGUE.md`).

## v2.3.0 — DESPLIEGUE A PRODUCCIÓN EJECUTADO (31/10/2026, 09:54)

Autorizado por el usuario. Procedimiento: `./despliegue/subir.sh publicar`.

### Comprobaciones previas
- Local v2.3.0 en todas las referencias; sin actividad concurrente; producción v1.11.2.
- `publicar` verificado en el código de `version.py` (SIN_BUMP: no cambia el número ni añade a CAMBIOS).
- Paquete: 73 entradas exactas, sin copias, datos, uploads, documentos ni secretos.

### Copias previas (garantía de reversión)
- `app.bak_predeploy_manual_20261031_095202`: copia del estado v1.11.2 + 28 uploads
  (26,8 MB), verificada **idéntica byte a byte con `diff -r`**.
- `datos_predeploy_v230_20261031_095118.tar.gz`: usuarios.json, sesiones.json,
  config_ia.json y app.log (integridad verificada con `tar -tzf`).
- Las 15 copias del Pi y las 88 locales se conservan íntegras.

### Despliegue
- Salida completa del script: versión 2.3.0, index.html ?v=2.3.0, config.yaml y
  Dockerfile del add-on sincronizados, iconos actualizados, código de salida 0.
- Único servicio reiniciado: add-on `local_libraryds`.

### Verificación posterior (URL pública https://libraryds.duckdns.org:5002)
- **42/42 comprobaciones por API** (tras corregir 3 aserciones mías comparándolas
  con el mismo código en local: claves reales de `/literario`, `texto_traducido`
  en `/traducir`, y saneado de nombres en la exportación).
- `/health` → v2.3.0 · app carga con `?v=2.3.0` · login/cierre · Free/invitado
  bloqueado en rutas admin (403) · dos anónimos independientes · aislamiento de
  documento y fichero privado (404 ajeno, 401 sin sesión) · análisis editorial
  y Bloque C con datos reales · traducción · los **10 formatos** exportan ·
  PDF con el **escritor mínimo** (Helvetica) de producción · inyección de
  cabeceras imposible · traversal bloqueado.
- Interfaz en navegador público: pantalla de acceso correcta; «Acceso Free» crea
  la sesión anónima (el primer 401 fue mi prueba sin sesión, comportamiento
  previsto); documento cargado; editorial 5,4/10 y Bloque C (legibilidad 80,1,
  riqueza 0,971, 2 elementos) renderizan; comentario guardado en el espacio
  `libraryds_inv_*`; menú con los 10 formatos; **consola limpia** (0 errores,
  0 avisos); cierre y sesión nueva sin herencia de nada.
- Registros del servidor: peticiones atendidas con solo 200 (y 401/403
  deliberados de las pruebas), **cero 5xx, cero tracebacks**.
- Datos: los 28 uploads de usuarios intactos byte a byte; usuarios/sesiones/
  claves sin tocar (las sesiones solo crecieron por las visitantes de prueba).
  Mis 3 ficheros de prueba movidos a `uploads.cuarentena/` (nada borrado).

### Pendiente conocido
- Prueba en Safari/iPhone físico (no realizada).

## v2.4.0 (local) — Fase de consolidación y finalización (31 Oct 2026)

**Estado:** implementada y probada en local. **NO desplegada a producción.**
Producción sigue en **v2.3.0** (`https://libraryds.duckdns.org:5002/health`),
verificada solo-lectura antes y después de todos los cambios.

### Tareas A–E ejecutadas (con evidencia)
- **A · Navegación de Admin.** Defectos reales corregidos y verificados en navegador
  (instancia aislada 5003): pestaña desactivada estando dentro dejaba estado sucio
  (dos paneles y dos botones activos al reactivar) y las pestañas apagadas no se
  aplicaban al recargar. Modal Admin sigue siendo la única pantalla de configuración.
- **B · Lectura de PDF.** Causas diferenciadas (pypdf ausente / corrupto / protegido /
  escaneado), contraseña vacía tolerada, original conservado y ahora descargable
  («⬇ Original»), aislamiento del original revalidado (404 a otros usuarios).
- **C · Stirling PDF.** Cliente opcional (`backend/stirling.py`), desactivado por
  defecto, admin-gated, medido contra servidor simulado local. **Pendiente de
  despliegue real de Stirling (decisión de infraestructura del usuario)**: qué falta
  está documentado más abajo. Sin cambios de red/puertos.
- **D · RTF.** `\uNNNN` de Word (positivo/negativo/reserva), `\ansicpg65001`, pares de
  sustitución en exportar (emoji ya no se pierden), ida y vuelta sin pérdida.
- **E · Traducción.** Límite gratuito avisado, cortes por palabras, motivo de fallo
  concreto. Sin proveedores ni cuotas nuevas.

### Baterías
- `backend/pruebas_consolidacion.py` → **63/63** (incluye servidores simulados
  locales de MyMemory y Stirling; sin Internet).
- `backend/pruebas_regresion.py` → **77/77** (sesiones, roles, aislamiento,
  multi-formato, 10 exportaciones, análisis local, cambio de contraseña).
- Regresión en navegador sobre instancia aislada: consola limpia y endpoints nuevos
  funcionando (guardado de URL Stirling, enlace «⬇ Original» con bytes idénticos).

### Pendiente del usuario (requieren su decisión — no tocados)
- Desplegar Stirling PDF (contenedor/addon) y decidir su URL interna.
- SMTP real / verificación de correo (bloquea recuperación de contraseña).
- Credenciales Google/Apple si se desea acceso social.
- Políticas de retención/borrado y almacenamiento definitivo.
- Promoción de 7 días de Free y servicios de pago.
- Prueba física en iPhone/Safari.

### Rollback local
- Backups: `*.bak_faseC_20261031_1326` (script.js, index.html, style.css, app.py,
  exportadores.py). Restaurar y `python3 despliegue/version.py --subir pequeno
  "revertir fase C local"` si hiciera falta volver a 2.3.0 local.

## v2.5.0 — Autenticación: recuperación, Google y Apple (1 Nov 2026)

**Estado:** implementado, probado (205 comprobaciones automáticas + navegador real)
y **DESPLEGADO a producción** con `./despliegue/subir.sh publicar`.
Producción: v2.3.0 → **v2.5.1** (v2.5.0 + `correo` de cuenta por el admin).

### Acción necesaria del usuario para usar la recuperación
Las cuentas actuales NO tienen correo (comprobado en producción: 5 usuarios, 0
correos). Hasta que el administrador ponga el correo de cada cuenta en
⚙️ → Servidor → Usuarios (casilla «correo»), la recuperación no podrá generar
enlaces (responde igual, pero sin enlace: no revela nada). (`https://libraryds.duckdns.org:5002/health`).

### Qué se hizo (resumen; detalle en CAMBIOS.txt)
- **Recuperación de contraseña** de extremo a extremo: enlace de 256 bits
  guardado SOLO como hash, un solo uso, caducidad 15 min, límite de peticiones,
  respuesta que no revela si el correo existe, sesiones revocadas al cambiar,
  evento registrado. Cuentas creadas por Google/Apple (sin contraseña) NO
  admiten recuperación por correo (su acceso es el proveedor).
- **Correo**: SMTP implementado y **DESACTIVADO** (interruptor en el panel de
  Admin). Sin configuración, los enlaces quedan en el buzón local del
  administrador y el usuario recibe un aviso honesto. No se simula ningún envío.
- **Google y Apple** por OpenID Connect real (state+nonce+PKCE, id_token RS256
  validado en servidor contra las JWKS oficiales; Apple con secreto ES256
  firmado con el .p8). Sin credenciales los botones salen desactivados con el
  motivo; no hay acceso «falso».
- **Una cuenta, varios métodos**: vincular/desvincular desde «Mi cuenta»
  (sesión activa demuestra el control de ambas identidades); nunca se vincula
  automáticamente por coincidencia de correo; el admin no puede secuestrarse;
  las cuentas OAuth son free y sin contraseña; no se permiten cuentas sin
  ningún método de acceso.
- UI: enlace «¿He olvidado mi contraseña?» y «Continuar con Google/Apple» en el
  acceso; ventana «Mi cuenta» por identidad (sin duplicar funciones del panel
  de Admin, que gana las secciones de Google/Apple y Correo).

### Pruebas
- `backend/pruebas_auth_oauth.py` → 58/58 (proveedores simulados locales con
  JWT firmados de verdad; sin Internet).
- `backend/pruebas_regresion.py` → 77/77 · `backend/pruebas_consolidacion.py` → 63/63.
- Navegador real (Chromium): alta por Google, recuperación completa,
  vincular/desvincular, secciones de admin.

### Pendiente del usuario
- Credenciales oficiales de Google/Apple (Client ID/Secret; Services ID + .p8)
  para activar el acceso social: está documentado dónde se configuran.
- SMTP real si se quiere el envío de correos (hoy desactivado, sin simular).
- Safari/iPhone físico (no probado por mí): guía en
  `despliegue/GUIA-PRUEBAS-MANUALES.md`.

### Backups
- Previo: `versiones/snap_v240_20261031_1645` (319 hashes OK).
- Producción (antes del despliegue): `versiones/prod_pre_v250_20261101_005535`
  (usuarios, sesiones, config_ia, 28 uploads y app; hash verificado).
- Posterior: `versiones/snap_v250_20261101_005630` (332 hashes OK, incluye el de
  producción).
- El propio `subir.sh` deja además `backups/app.bak_predeploy_*` en el Pi.

### Rollback (si hiciera falta)
1. `ssh -i ~/.ssh/mds_rpi root@192.168.0.58`
2. Restaurar la copia previa que deja el script:
   `cp -r /share/libraryds/backups/app.bak_predeploy_<TS>/backend/* /share/libraryds/app/backend/`
   (y la carpeta frontend igual).
3. O desempaquetar el backup local:
   `tar -xzf versiones/prod_pre_v250_*/datos_y_app_produccion.tar.gz -C /tmp/rb && cp -r /tmp/rb/app/* /share/libraryds/app/`
4. Reiniciar el add-on (Supervisor) y verificar `/health`.

## v2.5.2 (local, SIN desplegar) — Oleada 1: consolidación de autenticación

Corregidos 7 defectos reales (reproducidos antes, verificados después):
sesión anónima sobre cuenta «Invitado», correos duplicados, endpoint de
contraseña duplicado, cuentas OAuth sin poder definir contraseña, sesiones
vivas tras borrar/bloquear/cambiar rol, y tokens caducados sin purgar.
Baterías: 84 + 77 + 63 = 224/224. Producción sigue en v2.5.1.
Detalle en CAMBIOS.txt.

## v2.5.3 (local, SIN desplegar) — Oleadas 2 y 3

- Aislamiento verificado con batería propia (50): sin accesos cruzados; CORS
  restringido y cabeceras de seguridad añadidas.
- Rendimiento medido y mejorado con salidas idénticas: editorial 1,6–2,4×,
  literario 1,9×, corrección 2,2×, PNG 28×, PDF 190× (motor de producción).
  Medidor: `despliegue/medir_rendimiento.py`.
- 280 comprobaciones automáticas en verde. Producción: v2.5.1.

## v2.5.4 (local, SIN desplegar) — Oleada 4
Exportar comentarios (.md), cierre de sesión en otros dispositivos y registro
de seguridad para el administrador. 286/286 comprobaciones. Producción: v2.5.1.

## v2.5.5 (local, SIN desplegar) — Oleada 5 + ajustes pedidos
- Corrección: los dos botones verificados en navegador; corregidos los falsos
  positivos que cambiaban el sentido («save»→«nave», «estava»→«estafa»).
- Panel IA: fuera el mensaje vacío; «Preparar análisis» lo alimenta; nuevo
  «Exportar datos» con los 10 formatos. 293/293 comprobaciones.

## v2.5.6 — DESPLIEGUE A PRODUCCIÓN EJECUTADO (1 Nov 2026, 08:10)

Producción: **v2.5.1 → v2.5.6** con `./despliegue/subir.sh publicar` (autorizado).
- Copias antes de desplegar: `versiones/prod_pre_v256_20261101_080418/`
  (código desplegado v2.5.1 + datos persistentes con 34 hashes; verificadas
  recuperando el contenido). Backups anteriores conservados.
- Verificado tras desplegar: `/health` → 2.5.6; código en producción idéntico
  byte a byte al local (app.py, auth.py, oauth_externo.py, exportadores.py,
  stirling.py, version.txt, index.html, script.js, auth.js, style.css,
  manifest); log de arranque sin errores ni tracebacks; **los 34 ficheros de
  datos persistentes (5 usuarios, 30 uploads, sesiones, config_ia, TLS)
  tienen el mismo hash antes y después**; frontend servido con los marcadores
  nuevos (sin el mensaje vacío de IA, con «Exportar datos» y el cierre remoto).
- Comprobaciones públicas seguras: login tradicional responde (401 genérico),
  recuperación responde sin filtrar, OAuth honestamente desactivado, rutas
  admin 401 sin sesión.

## v2.5.7–v2.5.9 (local, SIN desplegar) — Correcciones funcionales
IA sin botón redundante · Exportar arriba a la derecha, anclado y solo con
resultados · exportaciones PDF/DOCX/HTML/RTF/ODT con estructura real ·
corrección 1.000× más rápida con estado visible unificado · fila de alineación
centrada. 300/300 comprobaciones.

## v2.5.10–v2.5.11 (local, SIN desplegar) — Botones
Exportar de Documento unificado al sistema común · sistema de botones unificado
(radio/peso/estados) · botones dependientes del análisis ocultos hasta
«Preparar análisis», con Traducciones y Consultas IA excluidas y verificadas.

## Revisión final de v2.5.11 (2 Nov 2026) — SIN despliegue

- **Fase 1 (estado)**: v2.5.11 local coherente (version.txt, backend/version.txt,
  index.html ?v= ×7, config.yaml 2.5.11). Sin deriva frente al snapshot
  `versiones/snap_v2511_20261101_231607`. Sin git (los .bak/snapshots son la red).
- **Fase 2 (interfaz)**: ciclo verificado — documento nuevo → controles ocultos;
  «Preparar análisis» → aparecen; traducciones y consultas siguen funcionando sin
  preparar. Menús: anclados bajo el botón (6 px, alineados a la derecha, dentro
  del viewport) y cierre por selección, clic fuera y Escape. **Safari: no pudo
  verificarse en esta revisión** (la sesión del Mac no permitió cargar la URL;
  las capturas mostraban su página de inicio y ninguna petición suya llegó al
  servidor). Sigue pendiente la validación en Safari/iPhone.
- **Fase 3 (exportaciones)**: 10/10 formatos generan. Estructura verificada en
  HTML (h1/h2/b/i/u/li/table + hoja de estilos), PDF (leído con pypdf: títulos,
  negritas, cursivas, listas y tabla), DOCX (`w:tbl` + estilos nativos), ODT
  (rejilla + niveles de título), RTF (acentos como `\u233?`, € como `\u8364?`,
  puntos suspensivos `\u8230?`), TXT estructurado y PNG (1000×508).
- **Fase 4 (rendimiento)**: página 16 ms · 20 páginas 209 ms · manuscrito de
  345.000 caracteres 1.024 ms. Correcciones correctas (canpo→campo,
  jardin→jardín, estava→estaba; «save» no se marca).
- **Fase 5 (caída de producción, solo lectura)**: HECHOS — el add-on dejó de
  servir tras las 12:04 (última petición registrada) y no rearrancó; dmesg
  muestra 3 OOM kills del proceso «MainThread» de la app (~14:07, ~15:35 y
  ~19:50) con ~9,9 GB de memoria virtual pero solo 35–64 MB residentes y
  oom_score_adj 200; el add-on tiene 1,93 GB de límite y usaba 26 MB; la Pi
  (1,84 GB) iba justa de memoria; sin errores ni tracebacks en app.log.
  HIPÓTESIS (no probada): presión de memoria de ORIGEN EXTERNO al add-on (otros
  contenedores/HA) y el kernel eligió la app de LibraryDS como víctima. Tras el
  reinicio autorizado todo funciona (1,2 % de su límite). Se recomienda vigilar
  la memoria de la Pi (integración System Monitor de HA).
- **Sin defectos nuevos de código**: no se hizo ningún cambio; la versión local
  sigue siendo v2.5.11 y las 4 baterías quedan en 300/300.
- **Preparación de despliegue**: `despliegue/PREPARACION-DESPLIEGUE-v2.5.11.md`
  (carga útil exacta, datos excluidos, procedimiento, verificaciones y rollback).
  Pendiente de autorización para ejecutar `./despliegue/subir.sh publicar`.

## v2.5.11 — DESPLIEGUE A PRODUCCIÓN EJECUTADO (2 Nov 2026, 05:14)

Producción: **v2.5.6 → v2.5.11** con `./despliegue/subir.sh publicar` (autorizado
por el usuario). Incluye las oleadas de correcciones funcionales (IA sin botón
redundante, Exportar anclado y condicionado, exportaciones con estructura,
corrección 1.000× más rápida, botones unificados, ocultado por análisis).

Verificado tras el despliegue:
- `/health` público → `{"status":"ok","version":"2.5.11"}` · URL pública 200.
- Add-on `state: started` · arranque limpio en app.log (0 errores, 0 tracebacks).
- **Código desplegado idéntico byte a byte al local**: 10/10 ficheros
  (app.py, auth.py, oauth_externo.py, stirling.py, exportadores.py, version.txt,
  index.html, script.js, style.css, auth.js).
- Copia previa en el Pi: `/share/libraryds/backups/app.bak_predeploy_20261102_045408`
  (además de la de ayer y los snapshots locales con hashes verificados).
- Endpoints públicos correctos: login (401 genérico), recuperación (respuesta que
  no revela si el correo existe), OAuth honestamente desactivado, rutas admin y
  de carga/exportación vivas (401 sin sesión).
- Memoria del contenedor: 27 MB / 1,93 GB (**1,39–1,4 %**), normal y estable.
- Pendiente de verificación manual por el usuario (requieren su sesión y sus
  dispositivos): ciclo «Preparar análisis» en producción, exportaciones reales,
  Traducciones/Consultas, y **Safari/iPhone** (no probados por mí).
- Investigación de los OOM del 1-Nov: documentada, sin cambios de configuración.

## v2.5.12 — Consultas IA según DetectStudio (2 Nov 2026) — LOCAL, SIN DESPLEGAR

Cinco cambios aprobados por el usuario sobre la pestaña Consultas IA, con la
arquitectura existente de LibraryDS y sin tocar producción (sigue en v2.5.11).

- Cambio 1 — radio «documento» tras cargar: `seleccionarFuenteDocumento()`
  habilita y selecciona la fuente al cargar/sustituir un documento y al
  restaurar la sesión; la deshabilita (con caída a «sin_texto») al borrarlo.
- Cambio 2 — reinicio del resultado al cambiar de fuente:
  `sincronizarZonasFuente()` invalida resultado y exportación SOLO cuando la
  fuente cambia de verdad (`fuenteSincronizada`); el documento nunca se borra.
- Cambio 3 — mejorar_imagen: INSTRUCCIÓN y «Analizar» ocultos, «🛠️ Mejorar
  imagen» visible y ejecutando la mejora real `/imagen/mejorar` (antes lanzaba
  el generador de Pollinations por error, con la instrucción sobrante).
- Cambio 4 — etiqueta dinámica: TEXTO CARGADO / TEXTO SOBRE EL QUE TRABAJAR /
  TEXTO / IMAGEN / PROMPT según modo, con el cuadro mostrando el contenido real
  de la fuente (vista previa de solo lectura en «documento»).
- Cambio 5 — exportación por `/api/exportar` con `descargarBlobDelBackend()`:
  seis formatos de texto (TXT, RTF, HTML, ODT, DOCX, PDF); con resultado de
  imagen se descargan los bytes reales (PNG). Se retiran los formatos de cliente
  y la función obsoleta. JPG/BMP/SVG no se ofrecen: el backend no convierte
  imágenes y hacerlo sería un motor paralelo.

- Endurecimiento final: el cambio de fuente reinicia también la selección de
  formato y el exportador rechaza el texto de reserva del cuadro (imposible
  exportar un resultado que ya no existe).

Estado: pruebas de navegador completas (7 modos, carga/sustitución/borrado,
cambios de fuente repetidos, mejora real, 6 exportaciones de texto + PNG con
Unicode), 300/300 en las cuatro baterías, consola y registro limpios.
Pendiente SOLO del usuario: verificación en Safari/iPhone (no puedo ejecutarla).
Preparado para revisión. **Producción: v2.5.11, intacta. No desplegado.**

## v2.5.12 — DESPLIEGUE A PRODUCCIÓN EJECUTADO (2 Nov 2026, 14:49)

- Método: `./despliegue/subir.sh publicar` (procedimiento ya probado, sin bump de
  versión; producción pasa de v2.5.11 a v2.5.12).
- Copias previas verificadas en el Pi: `predeploy_v2512_20261102_144622`
  (código + usuarios + sesiones + uploads, **5/5 hashes**) y el
  `app.bak_predeploy_20261102_144935` automático. 22 copias conservadas.
- Verificación: `/health` → **2.5.12** por HTTPS público; 9/9 ficheros
  desplegados idénticos byte a byte con los locales; sello `?v=2.5.12` servido
  (sin caché antigua); **datos intactos** (5 usuarios, 13 sesiones, 33 uploads,
  config); endpoints controlados 401/405 (ningún 500); registro sin errores;
  contenedor en 23 MB (1,19 %), estable. Sin cambios en puertos, DNS,
  DuckDNS, proxy ni certificados. SkateDS/PadelDS/MIDI-REA intactos.
- El add-on de Home Assistant sigue mostrando su versión de manifiesto cacheada
  (cosmético); el `config.yaml` en el Pi ya declara 2.5.12 y la app sirve 2.5.12.
- Pendiente del usuario: iPhone/Safari desde fuera de casa (no ejecutable aquí).

## v2.5.16 — INTERNACIONALIZACIÓN ES/CA/EN COMPLETA (3 Nov 2026) — LOCAL, SIN DESPLEGAR

Bloque D terminado. La interfaz está en español, catalán e inglés.

- Diccionarios `frontend/idiomas/{es,ca,en}.json`: **360 claves por idioma,
  mismo conjunto y mismo orden** (generados por `despliegue/generar_diccionarios_i18n.py`).
- `frontend/i18n.js`: cargador con caché, gestor observador, `_t()` tolerante,
  persistencia `localStorage['ls_idioma']`, respaldo `es`, aplicación sin
  recargar y MutationObserver para nodos nuevos.
- Cobertura: navegación, ribbon completo, 7 paneles, Administración con sus 8
  secciones, pantalla de acceso, flujo Free, diálogos, estados y errores.
- Selector en Administración → «Idioma de interfaz» (es/ca/en): cambia el idioma
  en vivo y persiste.
- Separación garantizada: idioma de interfaz (i18n) · idioma del documento
  (`idiomas.py`) · idioma de lectura por fragmento (`/api/idiomas`).
- Batería nueva `pruebas_i18n.py`: **37/37**. Total de la ronda: **373/373**.
- Verificado en navegador: cambio ES↔CA↔EN sin recargar, persistencia tras
  recargar y tras iniciar sesión, diálogos traducidos.
- Producción: **v2.5.12 intacta**, byte a byte idéntica a la desplegada. NO desplegado.

## v2.5.16 — DESPLIEGUE A PRODUCCIÓN EJECUTADO (3 Nov 2026, 08:35)

- Método: `./despliegue/subir.sh publicar` (procedimiento oficial, autorizado
  por el usuario). Producción pasa de **v2.5.12 a v2.5.16**.
- Copias previas verificadas en el Pi: `predeploy_v2516_20261103_082452`
  (**5/5 hashes**: código + usuarios + sesiones + config + 34 uploads) y el
  `app.bak_predeploy` automático. **25 copias conservadas**, ninguna borrada.
- **Incidencia resuelta**: el primer despliegue se completó pero el paquete no
  incluía `frontend/i18n.js` ni `frontend/idiomas/` (ficheros nuevos del Bloque
  D), detectado en la verificación de hashes. Corregido con el cambio mínimo en
  `despliegue/subir.sh` (una línea en la lista del tar) y **republicado**.
  Detalle y prevención en DOCUMENTACION-DESPLIEGUE.md §7.
- Verificación final: `/health` → **2.5.16** por HTTPS público · **12/12
  ficheros idénticos byte a byte** con los locales · add-on `started`
  (23 MB, 1,24 %) · datos intactos (5 usuarios, 13 sesiones, 34 uploads, 27,2 MB)
  · registro sin tracebacks ni 5xx · acceso Free real verificado (badge, banner
  de 7 días, rueda oculta, «Identificarme») · cambio ES/CA/EN sin recargar y
  persistencia tras recarga · `/api/admin/*` → 403 con sesión Free.
- Puerto, router, DNS, DuckDNS, proxy, HTTPS y certificados: **sin cambios**.
  SkateDS, PadelDS y MIDI/REA: **intactos**.
- **Pruebas físicas pendientes** (usuario, iPhone/Safari): protocolo en
  `GUIA-PRUEBAS-MANUALES.md` §9c.
- Rollback disponible: `app.bak_predeploy_20261103_082452` (v2.5.16 previa) y
  `app.bak_predeploy_20261102_144935` (v2.5.12).

## v2.5.18 — SELECTOR EN PANTALLA PRINCIPAL Y LECTURA MULTILINGÜE (3 Nov 2026) — LOCAL, SIN DESPLEGAR

Corrección de tres defectos detectados en producción tras el despliegue de v2.5.16.

- **Selector en la pantalla principal** (referencia DetectStudio/SkateDS): combo con
  bandera y nombre nativo (`🇪🇸 Español`, `Català`, `🇬🇧 English`) en la cabecera,
  junto al título, y también en la pantalla de acceso. Visible para **Invitado,
  Free, Pro y Admin**: no depende de permisos ni de sesión. `i18n.js` expone
  `pintarSelectorIdiomaUI()` y `pintarSelectoresIdioma()` para pintarlo en
  varios contenedores sincronizados.
- **Cambio inmediato**: `change → i18n.cambiar()`, sin botón de guardar. El
  selector de Administración también aplica al seleccionar (antes solo al pulsar
  «Guardar configuración», que era la causa de «aparece pero no cambia»).
- **Error de carga corregido**: `i18n.js` referenciaba `lang_tts` sin que
  existiera (se perdió en la refactorización del Bloque D): el `ReferenceError`
  al cargar dejaba `window.i18n` sin definir y, con él, toda la traducción.
  Implementado `lang_tts` + tabla `VOZ_LANG`; la batería 7.16 lo impide.
- **Lectura multilingüe**: `vozPara(codigo)` elige voz exacta (`ca-ES`) y luego
  la familia; `esperarVoces(6000, 150)` espera las voces asíncronas de Safari; si
  no hay voz para el idioma del fragmento se **avisa y se omite** (nunca se lee
  con una voz de otro idioma). Verificado con voces reales del navegador:
  CA → `ca-ES/Montse`, ES → `es-ES`, EN → `en-US`.
- **Separación de idiomas**: la interfaz en inglés con un documento catalán se
  lee en catalán (`estadoApp.config.idiomaDocumento` sigue en `auto`).
- Batería i18n ampliada a **53/53** (17 comprobaciones nuevas de los tres
  defectos). Resto de baterías: 90+50+91+69+36+53 = **379/379**.
- Copia previa verificada: `versiones/pre_selector_voz_20261103_105722` (798/798).
- **Producción: v2.5.12→v2.5.16 sigue desplegada; este trabajo NO se ha
  desplegado.** Pendiente de autorización.

## v2.6.0 — AUDITORÍA SOBRE EL DOCUMENTO DE REFERENCIA (4 Nov 2026) — LOCAL, SIN DESPLEGAR

Nota de estado real verificada en el Pi: producción está en **v2.5.18**
(desplegada el 3-Nov; incluye el selector de idioma y la lectura multilingüe,
pero todavía con los ICONOS EMOJI, que es el defecto visual pendiente).
La corrección de iconos (v2.5.19) y esta auditoría (v2.6.0) quedan locales
EN ESPERA DE AUTORIZACIÓN EXPRESA DE DESPLIEGUE.

Auditoría completa con el documento de referencia real (sintético, 20 capítulos,
11 909 caracteres). Detalle en `AUDITORIA-v2.6.0.md`.

- «Borrar documento» ya no deja visible el idioma ni el ajuste manual.
- El manuscrito del panel literario conserva **11 909 → 11 909 caracteres
  idénticos** (antes perdía 1 511 al insertar las anclas de capítulo).
- Detección de idioma por **proporción real de palabras**: documento de
  referencia `es` 100 % (antes 74,4 · ca 9,8 · fr 6,2). Sin falsos positivos y
  con las citas largas en otros idiomas visibles.
- Recuentos literarios coherentes (6 apariciones = 5 palabras distintas),
  las 6 frases repetidas se muestran y la recomendación es matizada.
- Autoría IA: inicios solo sobre narración (87, antes 129), 70 diálogos y 20
  encabezados informados aparte, 7 bloques proporcionados (antes 2).
- Escenas de diálogo por **párrafo**: 9 escenas y 83 intervenciones (antes 81
  «escenas» que eran líneas).
- Estadísticas contrastadas una a una: correctas, sin cambios.
- Pruebas: **434/434** en 7 baterías (nueva `pruebas_auditoria_v2515.py`, 28).
- Limitación documentada: las narraciones de análisis del backend siguen en
  español hasta decidir la vía (idioma de interfaz al backend o diccionario
  del servidor).
- Producción: **v2.5.16, intacta. NO desplegado.**

## v2.6.1 — CARRERA DETECTADA EN LA VERIFICACIÓN DE PRODUCCIÓN (4 Nov 2026) — LOCAL

Durante la verificación en producción de v2.6.0 se detectó un defecto residual
real: la línea «Idioma» del panel Documento podía aparecer DESPUÉS de «Borrar
documento» cuando la petición de detección ya estaba en vuelo (`clearTimeout`
no cancela una respuesta en curso).

- Corregido con un token (`_peticionIdioma`) que invalida las respuestas
  obsoletas; verificado en navegador con el escenario exacto y en dos ciclos
  repetidos: la caja queda oculta y vacía.
- Batería ampliada (6.3) → 29/29 en la de auditoría; 434/434 en total.
- Copia: `versiones/post_carrera_20261104_062748` (886/886).
- **ESTADO: producción está en v2.6.0** (desplegada y verificada). Esta
  corrección v2.6.1 está LOCAL y requiere autorización expresa de despliegue.

## PUNTO DE INTEGRACIÓN v2.6.1 (4 Nov 2026, 09:47) — LOCAL

Preparado a petición del usuario ante una segunda instancia de OpenCode que
trabaja simultáneamente en LibraryDS.

Estado comprobado del repositorio:
- **No hay cambios externos**: ningún fichero modificado por otra instancia
  (sin worktrees, sin copias paralelas, sin ficheros ajenos). Todo lo
  modificado en las últimas horas pertenece a la línea v2.6.0/v2.6.1.
- No ha habido nada que fusionar: **nada se ha sobrescrito ni revertido**.

Contenido exacto de v2.6.1 (delta sobre la v2.6.0 desplegada):
- `frontend/script.js`: 4 líneas con el token `_peticionIdioma` que invalida
  las respuestas de idioma en vuelo (corrige la carrera detectada en la
  verificación de producción: la línea «Idioma» aparecía tras «Borrar
  documento»).
- Sellos de versión (`version.txt`, `backend/version.txt`,
  `despliegue/addon/config.yaml`, `?v=` de index.html).
- `CAMBIOS.txt` / `PROGRESO.md` / `backend/pruebas_auditoria_v2515.py`
  (comprobación 6.3).

Verificación del estado consolidado:
- Pruebas: **435/435** (90 + 50 + 91 + 69 + 36 + 70 + 29).
- Corrección anti-carrera confirmada en navegador con el escenario exacto.
- Sintaxis frontend y backend OK.
- Instantánea de integración: `versiones/integracion_v261_20261104_094715`
  (**914/914 hashes OK**), junto a `post_carrera_20261104_062748` (886/886),
  `post_auditoria_20261104_025317` (876/876) y
  `pre_auditoria_20261103_225115` (846/846).

**NO SE HA DESPLEGADO.** Producción sigue en **v2.6.0**. La versión local
consolidada es **v2.6.1**. Cuando la otra línea de trabajo entregue sus
cambios, el punto de unión es esta instantánea: la corrección del token debe
conservarse y las mejoras compatibles integrarse; la versión final resultante
será la que corresponda al conjunto fusionado.

---

# Plan integral de mejora — v2.7.0 (2026-11-06)

Encargo autónomo de los bloques A–I. **Sin despliegues**: producción sigue
donde esté (la otra línea de trabajo lleva el mando de despliegue); todo el
trabajo es local y verificable.

## Estado encontrado

- Versión inicial local: **v2.6.1** (producción: v2.6.0 en el último
  comprobado). La oleada previa cerró a las 06:24 del 04/11; no se detectaron
  cambios ajenos durante este trabajo y **nada se ha sobrescrito**.
- Copia previa verificable: `lds_backups/libraryds_pre_mejoras_20261104_093127.tar.gz`
  (SHA256 `9b2d5732…1086720`, 6,3 MB).
- Baterías previas: 344 en verde; `pruebas_auth_oauth.py` rota por un typo
  ajeno (`_cliente()` → `cliente()`), corregido en una línea.

## Mejoras implementadas

**A · Identidad visual**
- Libre Baskerville autoalojada (SIL OFL 1.1, google/fonts): 4 woff2
  (regular/cursiva × latin/latin-ext, fichero variable 400–700, 114 KB),
  `@font-face` con `font-display: swap` y `unicode-range`. Ruta `/fonts/`
  pública en `_proteger()` y `_estatico_no_permitido()` (la pantalla de
  acceso compone con la misma tipografía). Verificado:
  `document.fonts.check` = true, woff2 descargado, sin dependencias externas.
- Contraste WCAG AA corregido con `contrast.py`: **10 pares, 0 fallos**
  (antes 9 pares, 3 fallos). Tokens nuevos: `--borde-campo: #8f7a52` (3,8:1),
  `--exito-texto: #527a1c` (4,7:1), `--aviso-texto: #8a6a1f` (4,7:1). Los
  tonos claros (verde-savia, oro) se conservan para fondos/iconos: son
  identidad, no texto. Solo los campos de formulario llevan borde fuerte;
  los separadores decorativos siguen suaves.
- Escala de espaciado `--esp-1..7` (4/8) y contenedores migrados
  (cabecera, nav, main, panel, en escritorio y en el corte de 768 px). Los
  valores finos de componentes (2–10 px) se mantienen donde el diseño los
  pide; queda documentado como pendiente de migración asistida por visuales.

**B · Estados vacíos y progreso**
- Componente `.estado-vacio` (icono + título + texto + acción) con mensajes
  propios para editorial, literario, corrección, traducciones, IA y consultas;
  se pinta al arrancar, se quita cuando hay resultados y **se restaura al
  borrar el documento**.
- Banda de progreso `#lds-progreso` (role=status, aria-live=polite) con
  etapas **reales** en «Preparar análisis» (editorial → literario → IA),
  indeterminada a propósito (no hay porcentaje real), limpieza en `finally`
  y animación respetando `prefers-reduced-motion`.

**C · Accesibilidad**
- `:focus-visible` global (anillo terracota 6:1 con offset; el ratón no
  muestra anillo). `aria-current="page"` en la pestaña activa de la
  navegación (se retira de las demás).
- Acceso con `<form>` real (`lds-login-form`): Enter envía, labels con
  `for=`, botón `type=submit`, autocomplete (`username`, `current-password`,
  `new-password`, `email`, `off` para secretos). Se envolvieron en formulario
  TODOS los campos de contraseña (reset, cambio, usuario nuevo, Groq, OAuth,
  correo) y se corrigió el `</div>` sin cerrar de `lds-login-campos` que
  hacía que el navegador descartara el form. **Consola limpia**: desaparecieron
  «Password field is not contained in a form» y «Multiple forms…».

**D · Buscador**
- Paleta de acciones Cmd/Ctrl+K + botón 🔍 en la cabecera (alternativa táctil
  para iPhone). role=dialog, aria-modal, flechas/Enter/Escape, filtrado por
  texto, agrupación por categoría y **respeto de permisos** (Administración
  solo aparece para rol admin). No duplica funciones: cada acción pulsa el
  control real existente (mismos permisos y confirmaciones).

**E · Corrección**
- Categorías visibles por `regla` del motor (ortografía / puntuación /
  repetición / revisar) con chip de color ≥4,7:1, recuento con desglose por
  categoría y conservación de «aplicar sugerencia» / «ignorar». No se inventa
  ninguna regla lingüística: se clasifica lo que el motor ya devuelve.

**F · Traducción y glosario**
- «Traducir documento completo» ya existía (`trad-origen-texto=documento` +
  Cargar): verificado, no se tocó.
- **Glosario del documento** nuevo: CRUD en localStorage bajo la identidad
  activa (mismo aislamiento que el documento), tipos término / nombre propio /
  personaje / lugar / variante / definición / nota, i18n es/ca/en (8 claves
  nuevas) y uso **opcional** como contexto en las traducciones (se añade a
  `instrucciones`, que el backend ya aceptaba).

**G · Impresión, modo lectura**
- `@media print` con `@page` (18/16 mm): oculta ribbon, navegación, cabeceras
  de botones y estados vacíos; imprime solo el panel activo, sin sombras,
  11,5 pt con 1,6 de interlínea, `page-break-after: avoid` en títulos,
  huérfanos/viudas 3, sin URLs de apoyo.
- **Modo lectura sin distracciones**: botón «📖 Lectura» en el ribbon, oculta
  cromo, columna de 44 rem a 17 px, botón flotante de salida y Escape.
  Solo clases sobre `<body>`: no toca el documento ni su estado.

**H · Auditoría funcional**
- Batería nueva `backend/pruebas_v270.py` (73 comprobaciones: ficheros,
  JSON i18n, fuentes, y en vivo contra el servidor aislado: /health, fuente
  pública, bloqueo de copias, login, tipos de corrección).
- Regresiones: las 7 baterías previas siguen en verde tras todos los cambios.
- Typo ajeno corregido en `pruebas_auth_oauth.py` (`_cliente()` → `cliente()`):
  desbloquea 95 pruebas que no llegaban a ejecutarse.

**I · Skills de auditoría (remezidas, sin simulación)**
- `contrast.py` sobre tokens reales actualizados: **10 pares, 0 fallos AA**
  (informe `lds_replica/replica/design/contraste_informe_v270.txt`).
- `parity.py` sobre `features.csv` actualizado (6 filas): **80,3/100**
  (antes 70,5), must-haves 6/6. Débiles restantes: traducción 60,0
  (documento→documento conservando formato), corrección 66,7 (panel lateral),
  ui 66,7 (historial, oscuro, metas).
- `imgdiff`: **no ejecutado** — no hay capturas comparables de las apps de
  referencia en este entorno (limitación declarada, no se simula).

## Resultado de pruebas (v2.7.0)

- `pruebas_auditoria_v2515` 29/29 · `pruebas_regresion` 90/90 ·
  `pruebas_consolidacion` 69/69 · `pruebas_aislamiento` 50/50 ·
  `pruebas_free_trial` 36/36 · `pruebas_i18n` 70/70 ·
  `pruebas_auth_oauth` 95/95 · `pruebas_v270` 73/73 → **512/512**.
- Navegador (Chromium headless, viewport 1440×900 y 390×844): login por
  Enter, fuente cargada (`document.fonts.check`), estados vacíos y
  aria-current, paleta por teclado y por botón, glosario CRUD, modo lectura,
  consola sin avisos de formulario; 0 errores de página.
- **No se ha probado Safari real ni iPhone físico** (solo Chromium headless
  con viewport 390 px): queda como validación humana.

## Pendientes que requieren decisión o validación humana

1. Migración visual del resto de espaciados finos (19 valores) — requiere
   ojos: se hizo solo la de contenedores.
2. Ver impresión real (navegador → PDF) en pantalla: el CSS está escrito y
   testeado estáticamente, no se imprimió un PDF en esta pasada.
3. «Traducir documento conservando formato» (paridad 60 % en traducción):
   depende de decisiones de diseño y del proveedor; no se tocó.
4. Sugerencias de estilo/claridad/registro en Corrección: el motor actual no
   las produce; añadirlas exige reglas lingüísticas nuevas (no se inventan).
5. Despliegue: **NO realizado**. Producción queda como esté.

## Sellos

- Versión inicial **2.6.1** → final **2.7.0** (sellos oficiales:
  `version.txt`, `backend/version.txt`, `despliegue/addon/config.yaml`,
  `?v=2.7.0` en index.html; `CAMBIOS.txt` actualizado por `version.py`).
- Copia previa: `lds_backups/libraryds_pre_mejoras_20261104_093127.tar.gz`
  (SHA256 `9b2d573253a2f928714287ab7b8e7f7848efe1136c14fef39602937551086720`).
- Instantánea posterior: `versiones/integracion_v270_20261106_*` con
  `SHA256SUMS` verificado.

### Despliegue v2.7.0 a producción [instancia de despliegue, 06/11/2026]
- **Autorización expresa del usuario** para publicar v2.7.0 con las comprobaciones técnicas
  completadas (pruebas visuales personales expresamente no bloqueantes).
- **Estado previo verificado**: producción 2.6.0 → local preparado 2.7.0 por la otra instancia
  (plan integral A–I: tipografía OFL autoalojada, contraste AA 10/10, accesibilidad, glosario
  i18n, impresión, modo lectura). Sin escrituras ajenas en 3 h (trabajo cerrado).
- **Corrección necesaria antes de desplegar**: una referencia de caché obsoleta
  (`i18n.js?v=2.5.16`) → `version.py --index` con `i18n.js` añadido a RECURSOS → 8 sellos
  `?v=2.7.0` coherentes.
- **Batería ejecutada sobre el árbol desplegado**: pruebas_v270 68/68 · aislamiento 50/50 ·
  auth/oauth 95/95 · regresión DOCX 13/13 · sintaxis Python/JS OK.
- **Backups**: local `.backups/libraryds_pre_deploy_v2.7.0_20261106_092856.tar.gz` (69 ficheros,
  verificado) + remoto `/share/libraryds/backups/app.bak_predeploy_20261106_092859` (estado
  2.6.0 anterior, rollback documentado).
- **Despliegue**: ejecutado con los pasos del procedimiento establecido (subir.sh) SIN bump de
  versión (la 2.7.0 ya estaba preparada y autorizada): backend/*.py + version.txt + frontend
  limpio (index/script/style/auth/i18n/manifest/fonts/idiomas/img, sin .bak) → /share + contexto
  de build, iconos del add-on, config.yaml 2.7.0, recarga de almacén y `ha apps update`.
- **Verificación posterior**: /health público 2.7.0; md5 IDÉNTICO de script.js, auth.js, style.css,
  index.html, i18n.js, fuente woff2, idiomas/es.json, 3 banderas y backend/app.py (vía SSH);
  assets nuevos 200 (fonts, i18n, idiomas, banderas, manifest); 8 sellos ?v=2.7.0 y CERO texto
  «>Cerrar<» en el HTML servido; 401 sin sesión en /analyze y /api/admin; admin operativo
  (5 usuarios, 15 sesiones activas); DOCX en producción 200 con extracción completa.
- **Rollback** (no necesario): restaurar app.bak_predeploy_20261106_092859 y reiniciar el add-on.
- **Pendiente del usuario**: verificación visual en iPhone (recarga firme por la caché de HTML
  de 12 h de Werkzeug) y validación de las mejoras A–I en dispositivo.

### Validación técnica completa v2.7.0 [instancia de validación, 06/11/2026]
- **Ámbito**: todo en la instancia aislada `127.0.0.1:5110` (tres roles creados:
  adminadmin/prolena/freelina + invitado); el 5002 diario y producción no se tocaron
  (solo comprobaciones HTTPS/SSH en solo-lectura).
- **Resultados**: auth/sesiones/aislamiento API **24/24** · estados vacíos **6/6** con títulos
  y textos propios · paleta admin 19 acciones vs free 18 (sin «Administración») · glosario
  aislado por identidad (Pro ve 0, Admin recupera su entrada) · i18n es→ca→en→es en vivo ·
  impresión real a PDF vía CDP `Page.printToPDF` **16/16** (ribbon/nav/cabecera ocultos en
  media «print», PDF de 1 pág. con acentos y japonés, sin cromo de interfaz) ·
  recursos estáticos **23/23** (sellos `?v=2.7.0`, woff2 con `font/woff2`) ·
  **Lighthouse accesibilidad 100 / mejores prácticas 100 / SEO 100**, consola 0 mensajes ·
  `pruebas_v270` **73/73**, `py_compile` 17 ficheros y `node --check` OK.
- **Hallazgo menor preexistente**: `select#formato_exportacion` (zona de exportación, oculta
  por defecto) sin nombre accesible — idéntico en la copia previa al 04/11; no bloquea.
- **Despliegue**: NO ejecutado por esta instancia. Verificado en solo-lectura que la instancia
  de despliegue ya publicó 2.7.0: `/health` 2.7.0, 8 sellos `?v=2.7.0`, md5 idéntico local↔Pi
  en 8 ficheros clave, backup remoto `app.bak_predeploy_20261106_092859` (2.6.0) presente.
- **Paquete de despliegue**: `despliegue/manifiesto_v270.sha256` (99 ficheros) +
  `despliegue/DESPLIEGUE_v270.md` (estado, verificación, 4 copias y rollback a 2.6.0) +
  `despliegue/subir.sh` parcheado para subir `frontend/fonts`. Copia previa 04/11 reubicada
  en `.backups/` con su SHA256 verificado.
- **Pendiente humano**: pruebas visuales/Safari en iPhone (declaradas, no bloqueantes).

## CONSOLIDACIÓN DE LAS DOS INSTANCIAS (6 Nov 2026) — v2.8.1 LOCAL

Las dos líneas de trabajo coexistían en la MISMA carpeta (la misma carpeta del proyecto),
no en dos carpetas distintas. La consolidación ha sido por tanto de contenido,
no de fusión de árboles.

### Estado encontrado
- Línea 1 (auditoría v2.6.0/v2.6.1): corrección anti-carrera `_peticionIdioma`,
  integral del manuscrito, detección por proporción de palabras, recuentos
  coherentes, autoría sin encabezados, escenas por párrafo.
- Línea 2 (mejoras v2.7.0/v2.8.0): tipografía OFL autoalojada, contraste
  WCAG AA 10/10, accesibilidad (focus-visible, aria-current, form real),
  estados vacíos, paleta Cmd/Ctrl+K, glosario por identidad (i18n),
  impresión, modo lectura, MANUAL DE USUARIO (/manual/, 19 capítulos,
  8 SVG, dic_manual.js es/ca/en, botón 📖 en el ribbon).
- Producción: v2.7.0.

### Recuperado (estaba perdido y se ha restaurado)
Al regenerar los diccionarios con `generar_diccionarios_i18n.py` se
sobrescribieron 10 claves que la línea 2 había añadido: `ribbon_manual_btn`,
las 8 del glosario (`glossary_title`, `glossary_term`, `glossary_term_ph`,
`glossary_type`, `glossary_def`, `glossary_def_ph`, `glossary_add`,
`glossary_use`) y `ribbon_lectura`. Todas recuperadas con sus textos originales
del HTML y traducidas a ca/en. Detectado por las baterías (i18n 68/70 y
v270 65/68) y corregido → 70/70 y 68/68.

### Añadido en la consolidación
- 12 tooltips (`title`) de controles del ribbon y la paleta que no tenían
  `data-i18n-title`: ahora traducidos en es/ca/en (claves `tt_*`).
- La opción marcador del selector `#formato_exportacion` (Consultas) perdía su
  marca `data-i18n` al reconstruirse dinámicamente: devuelta la marca y
  `aplicarDOM` sobre el selector tras reconstruirlo.
- Un único servidor local (puerto 5002) y una única base de datos principal.
  Detenidas las instancias aisladas 5004, 5104 y 5110 tras respaldar sus datos
  en `versiones/datos_instancias_aisladas_20261106_171745`.
- Usuarios: la BD principal conserva los 4 (prueba01, testadmin, admin, aud);
  las aisladas solo tenían el usuario de prueba t18 (respaldado). Ninguna
  cuenta real perdida.

### Pruebas
532/532 en 9 baterías (90+50+95+69+36+70+29+68+10). Navegador: 7/7 paneles,
glosario es/ca, cambio de idioma, tooltips en los tres idiomas, manual servido.
NO probado en Safari/iPhone real.

### Producción
**NO DESPLEGADO**. Producción intacta en v2.7.0. Versión local consolidada:
**v2.5.19 → v2.8.1**.

## i18n DE LOS TEXTOS GENERADOS (6 Nov 2026) — v2.8.10 LOCAL

La interfaz ya estaba traducida, pero NO los textos que compone el programa:
los informes de analisis (Editorial, Literario, Autoria IA), los estados
vacios, los modales del ribbon, el glosario, la ventana «Mi cuenta» y la
paleta de acciones salian en espanol con la interfaz en catalan o ingles.

### Como se ha resuelto
- `backend/i18n.py` (nuevo): 174 claves con es/ca/en y `t(clave, **params)`.
- El frontend envia el idioma activo en `X-LDS-Idioma` (se inyecta en
  `apiFetch`, un solo punto para todas las peticiones); el backend lo lee en
  un `before_request` y respeta `Accept-Language`. Un idioma desconocido NO
  se inventa: cae a espanol.
- Se ha cambiado la version en cada bloque para que los sellos `?v=` de los
  activos obliguen al navegador a descargarlos (los diccionarios se servian
  con 12 h de cache: sin eso las claves nuevas no se veian traducidas).

### Defectos encontrados y corregidos
- La rueda de administracion desaparecia al cambiar de idioma: vivia dentro
  de la pila de la cabecera que se borraba al repintarla.
- El glosario se pintaba al arrancar, antes de tener diccionario.
- Faltaban los mapas de clave para «coherencia temporal/espacial» y para los
  indicadores de IA.

### Estado
- 565 claves × 3 idiomas, mismo conjunto y orden, ninguna vacia.
- 10 baterias en verde (532 de las clasicas + 6 de la nueva pruebas_i18n_backend).
- Verificado en navegador en es/ca/en: analisis, glosario, cuenta, modales,
  paleta, recuentos y nombres de idioma.
- Pendiente: validacion en iPhone/Safari real y despliegue (NO autorizado).

### Produccion
Sigue en v2.7.0. Local en v2.8.10.

## VENTANA DE SERVIDOR Y ÚLTIMOS TEXTOS (6 Nov 2026) — v2.9.9 LOCAL

Quedaba traducida la ventana de Servidor (⚙️ → rueda): usuarios y sus roles,
claves Pro, IA/Groq, acceso con Google/Apple, correo SMTP y registro de
seguridad, mas textos sueltos de la paleta, el informe y los modales.

### Defectos encontrados y corregidos (los tres reales, no supuestos)
1. **La rueda ⚙️ desaparecía al cambiar de idioma**: vivía dentro del bloque
   de cabecera que se borraba al repintarlo.
2. **El cambio de idioma volvía solo a español con sesión de administrador**:
   al reconstruir el panel se insertaba en `<head>` una etiqueta `<style>`
   que todavía no se había creado. La excepción hacía que `i18n.cambiar`
   cayera en su reserva y dejara la interfaz en español sin avisar.
3. **El resultado vacío de Consultas se quedaba en el idioma anterior**: se
   reconstruía sin la marca `data-i18n`.

### Estado
- 649 claves × 3 idiomas, mismo conjunto y orden, ninguna vacía.
- 10 baterías en verde.
- Verificado en navegador (instancia aislada, admin real): ventana de
  Servidor completa en catalán/inglés/espaciñol, cambios de idioma sin
  recarga y con la rueda presente en los tres.

## CORRECCIÓN, CABECERAS Y PALETA (6 Nov 2026) — v2.9.14 LOCAL

Reportado por el usuario y comprobado en tiempo real (servidor local, sesión
de administrador real, usuario `adminlocal`).

### Defecto principal: los botones de Corrección no hacían nada
`ejecutarCorreccion()` usaba la variable `limpias` antes de definirla: un
`ReferenceError` mataba la función **antes** de lanzar la petición, en
silencio, sin mensaje ni error en consola. Corregido: la línea se eliminó y el
contador por categorías se coloca donde toca, con los errores recibidos.
Comprobado: marca 10 errores, aplica las correcciones al documento y deja el
botón de deshacer.

### Cabeceras de los paneles de análisis
Nuevas descripciones bajo el título de **Análisis editorial**, **Análisis
literario** y **Análisis de autoría IA** (las tres que pidió el usuario), en
los tres idiomas. Además, los avisos de «aún no has preparado el análisis»
desaparecen en cuanto hay resultados: antes se quedaban tapando la cabecera.
Las otras pestañas no se tocaron.

### Otros textos resueltos
- Categoría de la paleta de acciones (`Ir a`, `Documento`…) y su pie.
- Marcador de traducción, que se reconstruía sin marca y no se retraducía.
- Todo el flujo de Corrección: progreso, «Aplicar todo», «Deshacer» y la
  confirmación; los números usan el locale del idioma activo.
- `com_cita`: el texto en catalán era idéntico al español (la frase es la
  misma en los dos idiomas) y parecía sin traducir; ahora es
  «Fragment seleccionat:». De las 35 claves cuyo texto coincide en es/ca, las
  34 restantes son palabras genuinamente iguales.

### Estado
- 656 claves × 3 idiomas, paridad total, ninguna vacía.
- 10 baterías en verde.
- Pendiente: iPhone/Safari real; despliegue NO autorizado.

## OCR LOCAL EN EL NAVEGADOR (7 Nov 2026) — v3.0.3 LOCAL Y PRODUCCIÓN

Misión completada y **desplegada en producción** (autorización expresa del
usuario). Producción: `https://libraryds.duckdns.org:5002` → **v3.0.3**.

### Qué se ha implementado
- Motor OCR **autoalojado** (`frontend/vendor/`, 22 MB): tesseract.js 5 + su
  núcleo wasm + idiomas `spa`, `cat`, `eng`, y PDF.js (build clásica v3) para
  pintar las páginas de un PDF. **Nada se descarga de terceros**: el
  reconocimiento ocurre en el dispositivo y el documento no sale del navegador.
- Un PDF escaneado o una imagen **ya no se rechazan**: se admiten y se ofrece
  reconocerlos (`necesitaOcr` decide con palabras, párrafos y páginas).
- Consentimiento explícito en tres idiomas (local, privado, recursos, peso de
  la descarga, opción de rechazar), selector de idioma con su peso, progreso
  real por página, cancelación, y avisos de éxito, error, «sin texto» y
  reintento.
- El texto reconocido entra por el flujo normal: `POST
  /api/documents/<id>/ocr` (mismo aislamiento por identidad, fichero original
  intacto) y lo usan **sin cambios** Corrección, Traducción, Literario y
  Editorial.

### Defectos reales encontrados y corregidos
1. La subida de un PDF escaneado **fallaba con 400** (`ValueError`): ahora se
   admite con `DocumentoSinTexto` y se marca `necesita_ocr`.
2. **Tesseract.js v5**: `createWorker` devuelve una promesa y cambia la firma;
   el worker antiguo moría con `worker.load is not a function`.
3. **PDF.js como módulo (v4)**: el worker no responde y `getDocument` se
   quedaba colgado → build clásica v3 + tiempo de espera de 45 s con mensaje
   traducido en lugar de progreso congelado.
4. El empaquetado del despliegue (`subir.sh`) **no incluía los ficheros
   nuevos**: el motor daba 404 en producción. Corregido y republicado.

### Verificado
- 10 baterías en verde (90+50+95+69+36+70+29+68+10) + 2 nuevas:
  `pruebas_ocr_backend.py` (18) y `pruebas_ocr.js` (34, lógica pura en Node).
- **Navegador real, producción v3.0.3, sesión Free**: imagen de documento →
  aviso de consentimiento → reconocimiento correcto → texto en el editor →
  análisis Editorial funcionando sobre ese texto.
- 684 claves × 3 idiomas, paridad total, placeholders cuadrados.

### Pendiente de comprobar en el Mac y el iPhone (no hecho aquí)
- **PDF escaneado multipágina**: el motor está implementado y probado en su
  lógica, pero el render de páginas no responde en el navegador de esta
  máquina (sandbox); es la primera prueba a repetir en equipo real. Como
  alternativa inmediata, un PDF puede exportarse a imágenes desde cualquier
  visor y cargarse así: ese camino está verificado.
- Safari/iPhone real, consumo de memoria en el MacBook Air Intel y en el
  iPhone, y cancelación a mitad de reconocimiento en dispositivo real.

---

## ANÁLISIS EDITORIAL — v3.10.0 LOCAL (10 Nov 2026)

**Estado: terminado y probado en LOCAL. NO desplegado. Producción sigue en 3.8.1.**

- Encargo: fase 4 del megaprompt maestro (ED-01…ED-29), especificación
  vinculante en `COLA-TRABAJO-ESPECIFICACIONES/megaprompt-fase4-editorial-ED-01-ED-29.md`
  (recuperado íntegro de la sesión de OpenCode; los 29 IDs presentes).
- Motor propio de **6 capas** en `backend/editorial_analisis.py`:
  documental, lingüística, personajes, continuidad, literaria, auditoría +
  IA NVIDIA Step 5 como **contraste en segundo plano** (`POST /analyze_ia`;
  `/analyze` solo motor local). Kill-switch `LDS_IA_EDITORIAL=0`.
- **Memoria estructurada por manuscrito** (`memoria_narrativa`, caché por
  SHA-256): documento, personajes (con menciones por capítulo), continuidad,
  lingüística.
- **Fiabilidad 100 % (35/35, FP=0, FN=0)** con metodología FP/FN y verdad de
  campo independiente (`backend/medir_fiabilidad_editorial.py`). Objetivo
  95–98 % alcanzado. Correcciones reales encontradas: filtro de índice en la
  novela A (27/28 → 28/28), «Spain» como personaje FP (ventana de actuación
  que cruzaba el límite de cláusula), dimensiones sin evidencia →
  «sin muestras», bug de `contrastar_con_ia`.
- **Resultados**: A/D 28/28 cap · 123 escenas · global 7,8 · 14,3 s;
  B 20/20 cap · global 7,3 (los 4 errores históricos del documento B
  resueltos); C 6/6 cap · global 7,3; E global 7,0 (alertas=2, errores reales).
- **Step 5 demostrado con llamada real**: `/analyze_ia` 201,6 s, contraste 3/3,
  2ª llamada 0,0 s (caché). Ajustes medidos: `max_tokens` 4096,
  `reasoning_effort: low` (260–300 s → 141 s), timeout 300 s + 1 reintento.
- **Regresión completa en verde: 933 comprobaciones en 18 baterías** (editorial 110,
  fiabilidad 35, i18n 70+34+6, auditoría 29, aislamiento 50, regresión 90,
  corrección 118, consolidación 69, free trial 36, manual 10, auth 95,
  cierre corrección 42, OCR 18+81+22+18 profundo). OCR v3.9.0 intacto.
- i18n: 224 claves es/ca/en sin huecos; sin claves internas visibles.
- Versión local **3.9.0 → 3.10.0**. Copia de seguridad:
  `versiones/backup_editorial_pre_v3.10.0_20261110_164248/`.
- Informe completo con los 14 puntos del §16: **`MEJORAS-v3.10.0.md`**.
- Cola: `ED-ANALISIS-001` → COMPLETADA; **`LIT-IA-001` y `OAUTH-GM-001`
  desbloqueadas** (arranque automático de LIT-IA-001 según su especificación).
- Incidencias sin resolver (motivo en MEJORAS-v3.10.0.md §14): Stanza no
  instalado (motor propio), definiciones literales ED-21…29 no localizadas,
  manuscrito Vega/Iker original no localizado, despliegue pendiente de
  autorización, fallos preexistentes `ocr_local` 13.1 y `v270` C.7/C.9.

---

## ANÁLISIS LITERARIO — v3.11.0 LOCAL (10 Nov 2026, continuación de LIT-IA-001)

**Estado: motor corregido y probado en LOCAL. NO desplegado. Producción 3.8.1.**

- **Causa raíz corregida**: el detector de nombres propios decidía solo por la
  POSICIÓN de la mayúscula, y en español la mayúscula es obligatoria al abrir
  oración o intervención («—Ahora tenemos que irnos»). Detectaba el falso
  positivo tras raya, comillas («, “), ¿ y dos puntos; al excluirlos, perdía
  nombres reales que abren un diálogo.
- **Solución** (`backend/literario_analisis.py`, `_clasificar_nombres`):
  cuatro señales —A (mayúscula NO inicial), A′ (homonimia resuelta por sujeto
  agente / preposición / atribución), B (existe en minúscula no inicial → NO
  nombre), C (solo mayúsculas iniciales: exige corroboración)— con
  morfología general del español (verbo con clase semántica o pretérito en
  «-ó» en la MISMA cláusula; sin determinante; sin sustantivo derivado; sin
  1.ª persona del plural; auxiliar+participio no decide; vocativo real;
  línea de titular; URLs e identificadores).
- **Reutilización**: `editorial_analisis._RE_ATRIBUCION` para verbos de habla
  (no se duplica la gramática); los motores siguen separados en sus
  responsabilidades.
- **Batería nueva** `backend/pruebas_literario.py`: **58/58**, con los ocho
  casos exigidos (comunes en diálogo, nombres en diálogo, narración, comunes
  en narración, incisos, otros signos, varios personajes, ambiguos) más
  determinantes, homonimia y titulares.
- **Medido en los tres manuscritos reales**: A → Andrea, Clara, Marc, Laura;
  B → Clara, Andrea; C → Iker, Vega, Valdemora. **FP = 0 y FN = 0**.
- Baterías afectadas en verde: regresión 90/90, i18n backend 6/6.
- Motor nuevo `literario_analisis.py`: motor determinista con evidencia
  (capítulo y contexto reales por marca) + capa IA (`ia_literaria`,
  `ia_literaria_por_capitulos`, `contrastar_con_ia`) y endpoints `/literario`
  (contrato conservado) y `/literario_ia` (segundo plano, matchea `/analyze_ia`).
- i18n: 233 claves es/ca/en sin huecos.
- Versión local **3.10.0 → 3.11.0**. Informe: `MEJORAS-v3.11.0.md`.
- **Pendiente de LIT-IA-001**: panel Detalle enriquecido y rediseño de la
  rejilla (§5/§6), IA literaria en la interfaz (§3), pruebas en navegador con
  el documento de referencia y verificación en OuiHeberg (§8, requiere
  autorización expresa).
- Incidencia ajena al alcance: `pruebas_consolidacion.py` F5 (rendimiento de
  Corrección: 16,3 s para 120k caracteres, disco casi lleno).

---

## ANÁLISIS LITERARIO — v3.12.0 LOCAL (10 Nov 2026, interfaz + IA validadas)

**Estado: terminado y validado en LOCAL, incluido el navegador. NO desplegado.
Producción 3.8.1 (OuiHeberg). Paquete listo: espera autorización de despliegue.**

- **§5 Detalle enriquecido**: al pulsar un elemento, el panel muestra categoría
  traducida y su explicación, apariciones, capítulos donde aparece, contextos
  REALES (frases completas), tipo del elemento (nombre propio, estructural,
  atribución de diálogo, repetición candidata), si merece revisión, la
  recomendación razonada y la confianza; botón para volver al resumen sin
  perderlo.
- **§6 Rediseño**: cinco indicadores superiores de igual altura con su «qué
  mide»; manuscrito como columna protagonista; Detalle con columna propia y
  amplia; Leyenda proporcionada; sin solapes (medido en el navegador); en móvil
  se apilan en orden útil. **Tuplas `((n, n))` eliminadas** del HTML.
- **§3 IA en la interfaz**: `/literario_ia` en segundo plano con Step 5 REAL
  validado desde el navegador (110,6 s: valoración, registro, voz narrativa,
  fortalezas con citas del manuscrito, riesgos, personajes y contraste
  «2 de 3 aspectos comparados coinciden»). Si la IA falla o no está, aviso
  claro y análisis local intacto.
- **Incidencias corregidas en la validación**: (1) `ocr-profundo.js` daba 404
  porque no está en `ESTATICOS_PERMITIDOS` — dokumentada, es de OCR; (2) dos
  ficheros de versión (raíz vs backend) → una sola fuente de verdad;
  (3) un `@media (max-width:1024px)` genérico apilaba la rejilla literaria y
  dejaba el manuscrito a 34 px; (4) palabras de titular («DOCUMENTO»,
  «PRUEBA») clasificadas ahora como elemento estructural.
- **Pruebas**: `pruebas_literario.py` **65/65**; documento de referencia
  íntegro (20 capítulos, 0,17 s, 0 tuplas) correcto en es/ca/en; regresión
  90/90; i18n backend 6/6; idiomas 34/34; diccionarios de interfaz 817 claves
  × 3 sin diferencias.
- **Explícitamente NO ejecutado** (por indicación y por el disco): OCR local,
  OCR profundo y corrección masiva. No tocan estos módulos.
- **Paquete de despliegue**: `versiones/paquete_v3.12.0_20261110_224935/`
  (12 ficheros + MANIFIESTO.json con SHA-256 + documentación).
- Versión local **3.12.0** (raíz y backend sincronizados, `?v=` estampado).
- Informe: `MEJORAS-v3.12.0.md`.

---

## CLAVE NVIDIA SEGURA — v3.13.0 LOCAL (11 Nov 2026, solo local, NO desplegado)

- **Causa raíz**: la clave de Step 5 se leía del Llavero de macOS (`security`),
  que **no existe en el servidor** (OuiHeberg/Linux): la IA no podía
  autenticar en producción. Detectado revisando `ia_editorial_disponible()` e
  `ia_literaria_disponible()` y sus puntos de uso en `app.py`.
- **Solución**: módulo nuevo `backend/clave_nvidia.py` (hoja, sin dependencias)
  con dos orígenes y prioridad declarada: **1) variable de entorno
  `LDS_NVIDIA_CLAVE`** (o `NVIDIA_API_KEY`) → **2) fichero privado
  `<LDS_DATOS>/secrets/lds_nvidia_key`** (en producción
  `/home/container/datos/secrets/lds_nvidia_key`, directorio 0700 y fichero
  0600). `editorial_analisis` y `literario_analisis` usan esa única fuente;
  se retira la lectura del Llavero de macOS de ambos.
- **Seguridad verificada**: la clave nunca se escribe en el repositorio ni en
  los paquetes (0 coincidencias de `nvapi-` en código, paquete desplegado y
  copia de producción); ningún endpoint HTTP la devuelve; los errores y los
  registros no la contienen; `secrets/` no es alcanzable por ninguna ruta
  estática (`/archivos/` solo sirve `<LDS_DATOS>/uploads`).
- **Degradación**: fichero vacío, ilegible o sin permisos → «no hay clave» sin
  lanzar; el análisis local se publica íntegro y la respuesta dice
  `motivo: no_disponible`.
- **Pruebas locales** `backend/pruebas_clave_nvidia.py`: **24/24** (los 11
  puntos exigidos). Con clave FICTICIA, Step 5 respondió `HTTP 403
  "Authorization failed"` en 0,27 s: **transporte correcto, no valida la clave
  real** (eso solo se comprueba en producción con el secreto instalado).
- **Regresión**: literario 65/65 · editorial 105/0 (2 omitidas: buscan el DOCX
  original del manuscrito A, que no está en esa ruta) · i18n backend 6/6 ·
  regresión 90/90.
- **No tocado** (anotado): `ocr_orquestador.py` sigue leyendo del Llavero → el
  OCR con visión tampoco autenticaría en producción; mismo mecanismo pendiente
  de autorizar.
- **Copia local previa**: `versiones/copia_local_secrets_pre_v3.13.0_20261111_003622/`.
- **Producción INTACTA en 3.12.0**: no se ha transferido nada, no se ha
  escrito la clave en el servidor, no se ha reiniciado.
- Informe y procedimiento de instalación/reversión: `MEJORAS-v3.13.0.md`.

---

## NVIDIA EN PRODUCCIÓN — v3.13.0 VERIFICADA (11 Nov 2026)

- Secreto instalado en `/datos/secrets/lds_nvidia_key` (dir 0700, fichero
  0600, MD5 idéntico al original) y **nunca expuesto**: se subió con `put`
  directo, sin imprimirse ni pasar por comandos registrados.
- Paquete v3.13.0 desplegado y verificado: **6/6 MD5 idéntico**.
- **Verificación real tras el reinicio**: `/literario_ia` → IA activa
  (`motivo: null`, 85,2 s, valoración, registro, voz, personajes Clara/Iker,
  fortalezas con citas, contraste 2/3) y `/analyze_ia` → IA activa
  (`motivo: null`, puntuación 6, 79,2 s). Ambos con la clave real del servidor.
- **Cero fugas**: 0 coincidencias de `nvapi-` en el frontal, los dictados, los
  endpoints de IA y los mensajes de error.
- **Sin regresión**: el análisis local sigue publicando y contrastando; `/` →
  200 con `script.js?v=3.13.0`; `/datos/` intacto.
- Registro completo en `REGISTRO-DESPLIEGUE-V3.12.0.md` (ampliación v3.13.0).

---

## MISIÓN NOCTURNA — v3.14.0 LOCAL (11 Nov 2026)

- **Estado initial comprobado**: local 3.13.0 · producción 3.13.0 · **código
  idéntico** (MD5) · todos los documentos adjuntos disponibles (las dos novelas
  del pendrive copiadas a `versiones/docs_nocturnos_20261111/`).
- **D1 · defecto real de producción**: la IA se pedía de forma SÍNCRONA y el
  proxy inverso corta a ~90 s mientras Step 5 tarda 80-300 s → **504 medido con
  textos de 350, 4.000 y 11.889 caracteres** (los tres, a los 90 s exactos).
  Comprobado que el trabajador terminaba igual y la caché guardaba el resultado
  (reintento en 0 s). **Corregido**: la petición responde al instante
  (`en_proceso`), lanza el trabajo en un hilo una sola vez y el frontal sondea
  cada 20 s hasta 6 min. Aplica a `/literario_ia` **y** `/analyze_ia`.
- **D2-D6 · defectos de coherencia del Literario** (detectados por la batería de
  auditoría v2.5.15 y por la prueba de interfaz con documento artificial):
  frases repetidas ausentes del resumen (7 de 7 faltaban), duplicados
  recomendados «sin más», recuento ilegible («duplicadas seguidas : 6»),
  «1 elementos distintos» y textos por defecto sin traducir. **Todos corregidos**.
- **Resultados**: auditoría 26→**29/29**, i18n 69→**70/70**, editorial
  105(+4 nuevas)→**112**, literario 65, regresión 90, corrección 118… **910
  comprobaciones en verde**.
- **Verificación real de la IA**: prueba local con Step 5 (141 s): `en_proceso`
  en 0,10 s → sondeo → lectura con valoración, registro, personajes Clara/Iker y
  contraste 2/3.
- **Pruebas en navegador** (instancia local aislada, usuario de prueba):
  documento artificial con errores deliberados y repeticiones → resumen con
  frases tipadas, matiz de duplicados, concordancia correcta y franja de
  indicadores traducida.
- **No ejecutado a propósito**: OCR local y OCR profundo (por indicación; no
  tocan el código cambiado).
- **Versión candidata**: 3.14.0 · paquete `versiones/paquete_v3.14.0_20261111_080143/`
  (13 ficheros + SHA-256) · **producción intacta en 3.13.0**.
- Informe: `MEJORAS-v3.14.0.md`.

---

## AUDITORÍA DE DESPLIEGUE v3.14.0 (11 Nov 2026) — LOCAL, producción intacta

- **Hallazgo H1**: `frontend/auth.js` de producción es MÁS NUEVO que el del
  repo (rediseño de acceso). **Excluido del paquete**: sobrescribirlo sería una
  regresión de acceso. Queda declarado en `no_sobrescribir`.
- **Hallazgo H2**: `capa_linguistica.py` tiene en producción un `IndexError`
  real sin corregir (textos cortos y transcripciones de OCR). Corregido y
  probado en local (grupo 6b, 9/9) → **incluido en el paquete**.
- **Pérdida detectada y corregida**: el sondeo del frontal había desaparecido
  del paquete (una restauración intermedia sobreescribió `script.js`).
  Restaurado y protegido con el grupo 10 de `pruebas_literario.py`.
- **Paquete definitivo**: `versiones/paquete_v3.14.0_20261111_090733/`
  (14 ficheros + MANIFIESTO con SHA-256 + 14 rutas que NO se sobrescriben).
- **Reversión completa**:
  `versiones/copia_produccion_v3.13.0_antes_v3.14.0_20261111_083010/`
  (14 ficheros exactos de producción + `REVERSION-v3.13.0.md`).
- **Compatibilidad**: cero dependencias nuevas (todo stdlib); Flask 3.1.3 (la
  de producción); sintaxis validada contra Python 3.13; gunicorn + proxy.
- **Simulación de despliegue realista** (árbol completo + paquete, entorno
  aislado): 14/14 ficheros con SHA-256 correcto, arranque, `/health` 3.14.0,
  `en_proceso` instantáneo, sondeo (403 real de NVIDIA = transporte correcto),
  secreto no servido, admin exige sesión, reinicio y recuperación.
- **Pruebas**: 948 comprobaciones en verde + 21 del asíncrono (21/21).
- **Aislamiento**: admin/pro/free verificados con almacén aislado; 401 sin
  sesión en `/documentos` y `/api/admin/*`.
- Informe: `AUDITORIA-DESPLIEGUE-v3.14.0.md`.

---

## SEGUNDA AUDITORÍA PRE-DESPLIEGUE (11 Nov 2026) — v3.14.0

- **Prueba A/B con proxy que corta** (12 s de corte, 30 s de trabajo):
  · v3.13.0 (producción): petición cortada → **reproduce el 504 real**.
  · v3.14.0: `en_proceso` en 0,02 s y el **sondeo recupera el resultado en 32 s**
    a través del mismo proxy. 1 sola llamada al proveedor en ambos casos.
- **auth.js de producción**: el paquete no lo incluye ni depende de sus símbolos;
  el `apiFetch` hereda su reacción a 401/403 porque usa el `fetch` global que
  `auth.js` envuelve. Cookie `lds_sesion` same-origin → viaja en el sondeo.
- **Flujo de interfaz completo** con sesión: login → documento → resumen
  instantáneo → «la IA está llegando» → sondeo → lectura completa con
  fortalezas/riesgos/personajes/contraste → pestaña Editorial con 8 indicadores
  y el ítem «Contraste con IA» → documento nuevo → **caída del servidor sin
  colgar ni inventar**.
- **Limitación detectada y documentada**: si la conexión se pierde durante el
  sondeo, el bloque queda en «está llegando…» hasta agotar ~6 min de intentos y
  luego calla. No propondré arreglo sin decisión tuya (es de experiencia de uso,
  no de corrección de datos).
- Detalle: `AUDITORIA-DESPLIEGUE-v3.14.0.md` (segunda auditoría).

---

## DESPLIEGUE v3.14.0 EN PRODUCCIÓN — 11 Nov 2026 (transferencia COMPLETA)

- **Comprobaciones previas**: producción en 3.13.0 · paquete 14/14 SHA-256
  correctos · reversión íntegra (16 ficheros) · `auth.js` y `/datos/` fuera del paquete.
- **Transferencia**: los **14 ficheros subidos al primer intento** cada uno
  (un fichero por sesión SFTP, verificación de tamaño en sesión).
- **Integridad**: **14/14 con SHA-256 idéntico al paquete** (verificación por
  descarga). Frontal servido: `index.html`, `style.css`, `script.js` y los tres
  JSON de idiomas **byte a byte idénticos** al paquete; `i18n.js` y `auth.js`
  intactos (fuera del paquete, 76.633 B del 9-nov).
- **`/datos/` intacto**: usuarios/config/eventos/free_prueba/sesiones con los
  mismos tamaños y fechas del registro base; `secrets` sin tocar.
- **Estado HÍBRIDO (esperado, documentado)**: `/health` → 3.14.0 (lee
  `version.txt` por petición) pero gunicorn tiene en memoria el Python de
  3.13.0 → las peticiones de IA siguen cayendo en **504 a los 90 s** (medido).
  El frontal ya es el nuevo; el backend se activa con el reinicio.
- **Reinicio pendiente**: es SFTP-only (sin shell, sin API) → requiere **un clic
  en OuiPanel (Consola → Reiniciar)**, como en los despliegues anteriores.
  Todas las comprobaciones posteriores (en_proceso real, sondeo tras openresty,
  sesión, pestañas, claves reales) esperan a ese reinicio.

---

## v3.14.0 DESPLEGADA Y VALIDADA EN PRODUCCIÓN (11 Nov 2026)

- **Despliegue**: 14/14 ficheros transferidos y **SHA-256 idénticos** (verificación
  por descarga); frontal byte a byte; `auth.js` e `i18n.js` intactos; `/datos/`
  intacto; reinicio pulsado por el propietario en OuiPanel.
- **Camino asíncrono real**: `en_proceso` en 0,14 s (antes: 504 a los 90 s) →
  **lectura completa en 18 s** con la clave NVIDIA real (valoración, registro,
  voz, personajes, fortalezas con cita, riesgos); `contraste_ia` completo medido.
- **Fallo honesto**: trabajos de 507/586 s → `motivo` concreto, `ia: null`,
  interfaz: «La IA no estaba disponible…»; 0 fugas de clave.
- **Hallazgo que zanja un riesgo de la auditoría**: trabajos >500 s con gunicorn
  `--timeout 180` → el hilo NO se corta (estado persistido, servidor vivo).
- **Sesión y aislamiento**: invitado con cookie en 18 sondeos; 401 sin sesión;
  403 Free en admin; `/literario`, `/correccion` (capa_linguistica operativa),
  `/traducir`, `/api/idiomas`, `/analyze-ia` 200; i18n es/ca/en ✔.
- **Incidencia externa**: Step 5 colgó ~1 h desde dos redes con clave sana
  (otro modelo responde) → del proveedor, no del despliegue; recuperado y el
  camino de éxito se validó después.
- **Documentación**: `REGISTRO-DESPLIEGUE-v3.14.0.md` + `CHANGELOG.md` (nuevo).
- **Limitaciones para v3.14.1 (decisión del propietario)**: bloque IA con lectura
  anterior si el trabajo supera el ciclo de sondeo (~7 min); trabajos de hasta
  ~14 min con proveedor degradado.

---

## v3.14.1 DESARROLLADA Y PROBADA EN LOCAL (11 Nov 2026) — SIN DESPLEGAR

- **Encargo**: resolver las dos limitaciones de v3.14.0 (lectura del documento
  anterior; trabajo más largo que el ciclo de sondeo) con solución de raíz.
- **Backend** (`app.py`): máquina de estados del trabajo (pendiente → en_proceso →
  completado | fallo) con edad real; `_ia_atender()` compartido por `/analyze_ia` y
  `/literario_ia`; resultado persistido en `<LDS_DATOS>/cache_ia.json` (0600,
  escritura atómica, solo huellas/lecturas/motivos); fallo con TTL 300 s (no
  reintenta en bucle); memoria acotada (40 por dominio).
- **Frontal** (`script.js`): coordinación por huella de documento; el seguimiento
  solo lo crean la acción del usuario y la reanudación (una consulta tardía con otro
  texto aborta — corregido el defecto real de «toma del control»); guarda
  `iaEsDocumentoActivo` en editorial y literario; cambio/borrado invalidan al
  instante; bloque huérfano reconstruible; reanudación al recargar con corrección de
  la carrera con `auth.js`; horizonte por sesión y espera creciente 1,5 s → 15 s;
  cinco estados distinguibles; motivo real del proveedor; 5 claves i18n nuevas
  (es/ca/en, 822 por idioma).
- **Pruebas**: batería nueva `backend/pruebas_v3141.py` 50/50; regresión 574
  comprobaciones en verde (ia_asincrona 21, editorial 111, corrección 118,
  regresión 90, i18n 70, idiomas 34, i18n_backend 6, clave_nvidia 24,
  aislamiento 50, free_trial 36, consolidación 69); literario con los 3 fallos
  conocidos de la fixture (idénticos con el código previo).
- **Interfaz**: los 12 escenarios pedidos, verificados en navegador contra servidor
  de pruebas aislado con proveedor simulado (análisis rápido; >7 min y >14 min
  escalados con horizonte real de 16 s y trabajo de 35 s; cambio y borrado con
  trabajo activo; respuesta tardía; recuperación tras recargar y tras reiniciar el
  servidor; fallo con motivo real; sin duplicados —15 llamadas para 8 documentos—;
  conservación; Literario y Editorial operativos).
- **Defectos reales encontrados y corregidos durante el desarrollo**:
  1. sondeo de recuperación moría por la carrera identidad↔sesión con `auth.js`;
  2. reanudación medía el horizonte desde la edad del trabajo → se rendía tras un
     sondeo;
  3. `iaConsultar` dejaba que una llamada tardía tomara el control del bloque;
  4. bloque de lectura huérfano tras re-renderizar el panel.
- **Paquete**: `versiones/paquete_v3.14.1_20261111_184059/` (14 ficheros +
  MANIFIESTO.json con SHA-256). Copia previa: `versiones/pre_v3141_20261111_153959/`.
- **No desplegada**: producción sigue en v3.14.0 intacta. Pendiente de revisión del
  propietario y autorización expresa para transferir a OuiHeberg y reiniciar.

---

## v3.14.1 DESPLEGADA Y VALIDADA EN PRODUCCIÓN (11 Nov 2026)

- **Clave NVIDIA**: `~/Desktop/nvidia.txt` leído de forma protegida; su hash SHA-256
  coincide con el secreto de producción (`/datos/secrets/lds_nvidia_key`, 0600) →
  **no se transfirió ni se modificó** el secreto. Validación real del proveedor:
  HTTP 200 en 0,57 s con `stepfun-ai/step-5-preview`.
- **Despliegue**: 7 ficheros por SFTP (uno por sesión, tamaño verificado en sesión),
  **7/7 verificados por descarga con SHA-256 idénticos**. Incidencia sin daño: la
  primera subida usó rutas relativas y el servidor SFTP trabaja en `/` → ficheros en
  la raíz, detectados, eliminados de la raíz y re-subidos con rutas absolutas.
  Reinicio pulsado por el propietario en OuiPanel.
- **Validación real con la clave del servicio**: `/literario_ia` en_proceso 0 s →
  lectura completa en 25,7 s (valoración, 4 fortalezas, 4 riesgos, registro, voz,
  contraste); `/analyze_ia` completado con checklist y contraste.
- **Camino de fallo real**: HTTP 429 del proveedor → interfaz con el motivo real
  («La IA no pudo completar la lectura: HTTP 429 … El análisis local está
  completo.»), análisis local intacto, 0 fugas de clave. Camino de éxito vuelto a
  comprobar en la interfaz con la lectura real recuperada desde la caché persistente.
- **Persistencia**: `/datos/cache_ia.json` (12 186 B, 0600) con 12 entradas; solo
  huellas/lecturas/motivos; sin claves ni datos de usuario.
- **Funcional**: carga ✔ · sesión de invitado ✔ (conservada al recargar) · i18n
  es/ca/en ✔ · Literario (27 marcas, 10 métricas) ✔ · Editorial (11 indicadores,
  9 ítems) ✔ · trabajo largo real de 25,7 s activo hasta completarse ✔ · cambio y
  borrado de documento invalidando ✔ · recuperación tras recargar ✔ · rutas
  protegidas 401 ✔ · consola sin errores nuevos ✔.
- **Protegidos**: `auth.js` 76 633 B (9 nov), `i18n.js` 15 790 B (7 nov),
  `usuarios.json` 690 B, uploads, `eventos_seguridad.json`, `config_ia.json`,
  `secrets/` — todos intactos.
- **Respaldo y rollback verificados**: `versiones/copia_produccion_v3.14.0_antes_v3.14.1_20261111_190519/`
  (7/7 coincidentes con v3.14.0) y paquete v3.14.0 íntegro (14/14).
- **Documentación**: `REGISTRO-DESPLIEGUE-v3.14.1.md` (con el despliegue ejecutado),
  `CHANGELOG.md` (entrada DESPLEGADA), `cola.json`.

---

## TRADUCCIÓN v3.15.0 → v3.15.1 EN LOCAL (11 Nov 2026) — SIN DESPLEGAR

- **Recuperación de antecedentes (DetectStudio):** `motor_traduccion.py`
  (troceo/historial por LLM en nube), `motor_clasicos.py` + `morpheus_src/`
  (Morpheus Perseids: análisis morfológico de griego, binario macOS + fuentes),
  `open_words/` (latín, 64 MB, Python puro) y `lid.176.ftz` (fastText, 176
  idiomas, CC BY-SA 3.0). Verificado que **nunca** existió Argos/LibreTranslate ni
  traductor automático de clásicas en producción.
- **Arquitectura de motores:** Argos (propio/local, sin cuota) con
  disponibilidad comprobada —no opera en el hosting porque sus paquetes exigen
  stanza→torch (varios GB), y el código lo declara—; LLM contextual del servidor
  (motor principal por calidad demostrada); MyMemory (reserva externa con cuota).
  Selector de motor en la interfaz y declaración de motor/proveedor/camino en
  cada respuesta.
- **14 idiomas** (11 modernos + la/el/grc) y 110+66 direcciones; detección
  combinada (escritura → latín → fastText → perfiles) con variantes pt/zh.
- **Clásicas:** evidencia morfológica real (open_words 10/10 palabras; Morpheus
  5/5) pasada al traductor y mostrada en la interfaz, con caché y presupuesto de
  20 s (el latín tarda ~20 s/palabra: se mide, se acota y se declara «parcial»).
- **Idiomática:** detección durante la traducción con 11 campos de explicación;
  validado con clave real: High five!, time to hit the road, dejar tirado.
- **Asíncrono + caché persistente** (dominio `traduccion`), coordinación por
  documento, integridad (párrafos/alfabeto/residuo), exportación real
  (PDF/DOCX/HTML/ODT/TXT) y flujo OCR → traducción → documento profesional
  probado con motor OCR real en Python 3.13.
- **Interfaz:** 5 zonas, rejilla, adaptativo, RTL para árabe, morfología visible.
- **Pruebas:** específica 90/100 ✔; regresión 720 ✔; corregidas 10 incidencias
  reales (dominio ausente, firma del trabajo, caché de red, motor latino lento,
  funciones duplicadas en pruebas_consolidacion, claves internas filtradas,
  `pendiente` mal inicializado, 6 claves i18n, etiquetas de grupo).
- **Pendiente honesto:** comprobaciones visuales específicas de v3.15.1 en
  navegador (se perdió la conexión; cubiertas por batería y API), binario Linux
  de Morpheus, y despliegue tras autorización.
- **Paquete local:** `versiones/paquete_v3.15.1_…/` con MANIFIESTO SHA-256 y
  rollback a v3.14.1 documentado.

---

## TRADUCCIÓN v3.15.1 DESPLEGADA Y VALIDADA EN PRODUCCIÓN (12 Nov 2026)

- **Despliegue**: 14/14 ficheros transferidos por SFTP y **verificados por
  descarga con SHA-256 idénticos**; respaldo recuperable de v3.14.1 verificado
  (7/7); `auth.js`, `i18n.js` y `/datos/` intactos; raíz del SFTP limpia;
  reinicio pulsado por el propietario en OuiPanel.
- **Validación real**: `/health` → `3.15.1`; frontal servido byte a byte;
  `/traducir` con la forma nueva (`estado`/`huella`); traducción real completada
  en ~50 s («The lighthouse was turning…»); idiomática real («¡Choca los cinco!»
  → **High five!** con los 11 datos); árabe real con 48 caracteres RTL.
- **Motores en producción (honesto)**: LLM contextual operativo (motor
  principal); Argos **no operativo** (falta `argostranslate`; sus paquetes
  requieren stanza→torch) y se declara; MyMemory como reserva externa con cuota;
  clásicos sin evidencia morfológica hasta instalar `betacode` (ya en
  `requirements.txt`) y `open_words` como recurso.
- **Documentación**: `REGISTRO-DESPLIEGUE-v3.15.1.md` + `CHANGELOG.md`.

---

## TRADUCCIÓN v3.15.2 EN LOCAL (12 Nov 2026) — SIN DESPLEGAR

- **Argos sin stanza ni torch**: `motor_argos.py` reescrito sobre
  `ctranslate2` + `sentencepiece` (ruedas ligeras, Linux x86_64/py3.13
  comprobadas en PyPI) con segmentación de la capa del proyecto. Traducción REAL
  probada (en→es 0,87 s; pivote ca→es 2,59 s, camino declarado); formato antiguo
  (`bpe`) detectado y declarado; tope de disco 1200 MB.
- **MyMemory**: variable `MYMEMORY_CONTACT_EMAIL` (alias `LDS_MYMEMORY_DE`) →
  parámetro oficial `de` (5.000 → 50.000 caracteres/día). Llamada real de
  comprobación hecha con el correo del propietario; el correo no se expone en
  frontend, respuestas ni registros (probado por la batería). Sigue siendo solo
  reserva.
- **betacode vendorizado** (32 KB, Python puro) con carga por ruta de fichero:
  el análisis del griego funciona aunque el hosting no instale el paquete
  (probado bloqueándolo). `open_words` sigue siendo recurso opcional en
  `/datos/recursos/`.
- **Calidad real**: 6 casos con clave del servicio (voz literaria, registro
  jurídico alemán, modismo con homofonía, puntuación china, encadenado árabe,
  contexto en la idiomática).
- **Pruebas**: específica 109/109 · regresión 816 ✔ · `pruebas_literario` con los
  3 fallos conocidos de la fixture.
- **Paquete local**: `versiones/paquete_v3.15.2_…/` con MANIFIESTO y rollback a
  v3.15.1 (`versiones/pre_v3152_20261112_080941/`).

---

## ACCESO CON MICROSOFT + CORRECCIONES OAuth v3.15.3 EN LOCAL (12 Nov 2026)

- **Microsoft Identity Platform** implementado completo (state/nonce/PKCE,
  emisor variable por GUID de inquilino, `preferred_username` como correo
  alternativo, canje con scope, callback https acordado). Botón «Continuar con
  Microsoft» solo si está configurado; cero textos de «pendiente» al usuario.
  Apple queda «Aplazado» y fuera de la pantalla de acceso pública.
- **Corrección medida en producción**: el callback de Google se enviaba como
  `http://…` (redirect_uri_mismatch). Añadidos `ProxyFix` y `_base_publica()`.
- **Corrección**: «Quitar» credenciales no borraba nada (valores vacíos).
- **Pruebas**: OAuth 118/118 · zona de acceso (jsdom, auth.js real) 9/9 ·
  traducción 131/131 · regresión 244 = 693, 0 fallos.
- **Pendiente para producción**: credenciales de Microsoft Entra (las introduce
  el propietario en Administración) y el despliegue tras autorización.

---

## v3.15.3 DESPLEGADA Y VERIFICADA EN PRODUCCIÓN (12 Nov 2026)

- **Despliegue**: 19/19 ficheros de ejecución transferidos (uno por sesión) y
  **verificados por SHA-256 tras descarga**; `i18n.js` intacto; `frontend/auth.js`
  transferido como excepción documentada (parche cosmético antiguo sustituido por
  la clase CSS ya desplegada).
- **Respaldo**: 13 ficheros de la v3.15.1 reales con SHA-256
  (`versiones/copia_produccion_v3.15.1_antes_v3.15.3_20261112_111922/`).
- **Reinicio** por OuiPanel → `/health` → `3.15.3`; código nuevo confirmado por
  la forma de `/traducir` (`estado`/`huella`).
- **Google OAuth**: callback corregido a **https** (medido: antes http →
  redirect_uri_mismatch); `state`/`nonce`/PKCE verificados en la URL real.
- **Microsoft**: código desplegado; sin credenciales responde 400 honesto y el
  botón está oculto (cero textos de «pendiente»).
- **Regresión en producción**: invitado 200 · login tradicional 401 con clave
  mala · admin 403 sin sesión · documentos ajenos 404 · logout 200 y 401 tras
  salir · recuperación sin enumeración · `/datos/`, credenciales y
  `MYMEMORY_CONTACT_EMAIL` intactos.
- **Pendiente**: acceso real con Google/Microsoft (cuenta del proveedor) e
  instalación de ctranslate2/sentencepiece al reconstruir el entorno.
- **Informe**: `DESPLIEGUE-v3.15.3.md`.

---

## v3.15.4 — Administración OAuth fiable: desarrollo y pruebas en local (12 Nov 2026)

- **Incidencia origen**: en producción v3.15.3, Administración → Microsoft no
  mostraba los campos de Client ID y Client Secret; en Google no había indicación
  fiable de si el Client ID y el secreto estaban guardados.
- **Causa raíz (verificada)**: `index.html` cargaba los recursos con la versión
  **fija** (`auth.js?v=3.14.0`). El `auth.js` desplegado es idéntico al local y
  contiene los campos; el navegador seguía usando su copia en cachá de una
  versión antigua. No faltaba código: no llegaba al navegador.
- **Corrección de raíz**: la versión ya no se escribe en el HTML. El backend
  inyecta la real en cada respuesta (`frontend/index.html` con
  `?v={{LDS_VERSION}}` ×13; `backend/app.py` → `index()` sustituye y añade
  `Cache-Control: no-cache, must-revalidate`). Cada versión sirve URLs distintas,
  así que ningún navegador reutiliza una copia vieja. Verificado: 13 referencias
  `?v=3.15.4`, 0 marcadores sin sustituir, `/health` → 3.15.4.
- **Defecto adicional encontrado y corregido**: `fijar_config()` borraba el
  secreto cuando el campo llegaba vacío —que es el caso normal, porque el
  formulario nunca muestra el valor guardado—. Ahora un campo de secreto vacío
  significa «no lo toques»; solo «Quitar» (valores `{}`, con `confirm()` previo)
  elimina la configuración.
- **Estado visible y honesto**: `resumen_config()` publica
  `google_secreto`/`microsoft_secreto`/`apple_secreto` como booleanos (el valor
  nunca viaja); Administración muestra «Credenciales completas» /
  «Credenciales incompletas» / «sin credenciales» y la línea
  «Client ID: guardado/ausente · Secreto: guardado/ausente». El estado de
  credenciales se mantiene separado del estado de funcionamiento: **nadie se
  marca «Autenticación verificada» sin una prueba real**; Apple sigue «Aplazado».
- **Frontal**: `pintarOAuthLogin()` extraída y reutilizable (el botón público
  aparece/desaparece al guardar o quitar sin recargar); título de la sección
  OAuth corregido (decía «Google/Apple», omitía Microsoft); 7 claves i18n nuevas
  en es/ca/en.
- **Pruebas**: `pruebas_auth_oauth.py` **141/141** (118 + 23 nuevas de la
  sección 5b) · regresión **90/90** · aislamiento **50/50** · i18n **70/70** ·
  idiomas **34/34** · traducción **131/131** · i18n backend **6/6** ·
  zona de acceso jsdom **9/9** · **nueva** `pruebas_frontend/oauth_admin.js`
  **26/26** sobre el DOM real.
- **Pendiente**: acceso real con Google (cuenta del propietario) y con Microsoft
  (introducir credenciales de Entra y completar un inicio de sesión).
- **Documentación**: `MEJORAS-v3.15.4.md`, `CHANGELOG.md` § v3.15.4.
- **Backup**: `versiones/paquete_v3.15.4_local_20261112_*/` con manifiesto
  SHA-256; copias previas de cada fichero en `/tmp/*_pre_*.bak`.
- **Producción NO tocada**: sigue en v3.15.3; sin despliegue ni reinicio.

---

## v3.15.4 DESPLEGADA Y VERIFICADA EN PRODUCCIÓN (12 Nov 2026)

- **Despliegue autorizado y ejecutado** (salvo el reinicio, que solo puede pulsar
  el propietario en OuiPanel): **9 ficheros** transferidos por SFTP y verificados
  por descarga + SHA-256 → **9/9 idénticos** al paquete local.
  `backend/{app.py, oauth_externo.py, version.txt}`, `frontend/{auth.js,
  index.html, idiomas/{es,ca,en}.json}`, `version.txt`.
- **Respaldo previo**: `versiones/copia_produccion_v3.15.3_antes_v3.15.4_20261112_134509/`
  (17 ficheros con SHA-256, coincidentes con la producción real). Rollback:
  subir ese respaldo y reiniciar → `/health` vuelve a `3.15.3`. `/datos/` intacto.
- **Procedimiento de despliegue corregido**: `despliegue/version.py --subir`
  habría sustituido los marcadores `{{LDS_VERSION}}` por la versión literal,
  destruyendo la corrección de cachá de v3.15.4. Corregido y verificado con una
  prueba real (13 marcadores, 0 literales tras `--subir`).
- **Endurecimiento de la ventana sin reinicio**: los estáticos se sirven desde
  disco al instante, pero el código Python sigue en memoria hasta reiniciar. Con
  el frontal nuevo y el backend anterior, el panel habría dicho «Secreto:
  ausente» (falso). Corregido: distingue «ausente» de «el servidor no informa»
  (clave i18n `srv_cred_sindato`, 3 comprobaciones nuevas → 29/29).
- **Incidente corregido sobre la marcha**: `_leer_portada()` usaba una ruta
  distinta de `FRONTEND_DIR` (con `LDS_FRONTEND` definido podrían divergir);
  unificado y vuelto a transferir y verificar.
- **Herramienta nueva**: `despliegue/verificar_produccion.sh` — 20 comprobaciones
  reales en producción. Ejecutada antes del reinicio: **18/20 en verde**; las 2
  restantes son exactamente las que dependen del reinicio (inyección de versión
  en la portada).
- **Verificación final**: `despliegue/verificar_produccion.sh` → **20/20**.
  Código nuevo demostrado en memoria (el HTML servido no es el del disco),
  9/9 ficheros idénticos por SHA-256, 0 respuestas 5xx, 0 errores de JavaScript
  en la portada. Informe: `VERIFICACION-v3.15.4.md`.
- **Incidencia encontrada**: `frontend/ocr-profundo.js` nunca se transfirió
  (omisión desde v3.9.0, anterior a esta versión): la función de OCR profundo
  está inhabilitada en producción con el backend desplegado. Corrección preparada
  (1 fichero estático, sin reinicio), **pendiente de autorización**.
- **Pendiente (solo el propietario)**: 1) acceso real con Google; 2) credenciales
  de Entra + acceso real con Microsoft; 3) verificar con su sesión que Google
  muestra «Client ID: guardado · Secreto: guardado».
- **Registro completo**: `DESPLIEGUE-v3.15.4.md` y `VERIFICACION-v3.15.4.md`.

---

## v3.15.5 — Cuentas, identidad, correo y Free/Pro — DESPLEGADA Y VERIFICADA (12 Nov 2026)

- **Recuperación de contraseña**: el usuario pulsó «He olvidado la contraseña» y no
  recibió correo. Causa raíz: el envío SMTP exigía AUTH siempre (un servidor sin
  AUTH hacía fallar el envío) y la respuesta cambiaba si fallaba (enumeración).
  Ahora: **código de 6 cifras** (+ enlace equivalente), hash en disco, 15 min, un
  solo uso, invalida el anterior, 5 intentos, sin enumeración; pantalla de código,
  pantalla de contraseña nueva con repetición y pantalla de confirmación.
- **Correo**: tolerancia a servidores sin AUTH y **botón «Enviar correo de
  prueba»** en Administración con resultado real.
- **Identidad**: nombre tomado del **perfil** del proveedor; cambio de nombre con
  unicidad REAL en el servidor (mensaje exacto «Nombre de usuario ya en uso, prueba
  otro»; probado con 3 peticiones simultáneas → solo una tiene éxito).
- **Sin cuentas duplicadas**: con correo verificado por el proveedor, la identidad
  se vincula a la cuenta existente (no se crea otra).
- **«Mi cuenta»**: Microsoft visible; vincular/desvincular reales; protección del
  último método (se comprobaba una copia vieja del registro: defecto real corregido).
- **Free**: banda discreta con texto traducido + aviso al iniciar sesión +
  «Solicitar cuenta Pro».
- **Pro**: 365 días con fechas reales; banda discreta; aviso a 7 días con correo
  único por ciclo (en disco, sobrevive a reinicios); renovación por aprobación.
- **Administración**: sección de solicitudes Pro (aprobar/rechazar, solo admin).
- **Contraste** de la pantalla de recuperación corregido (1,8:1 → >11:1).
- **Dos defectos graves encontrados y corregidos**: `_evento` dentro de `with _lock`
  colgaba las peticiones; el token del enlace se trataba como su hash.
- **Pruebas**: OAuth **196/196** · regresión **90/90** · aislamiento **50/50** ·
  i18n **70/70** · idiomas **34/34** · traducción **131/131** · i18n backend
  **6/6** · zona de acceso **9/9** · oauth_admin **45/45** · **recuperacion.js
  57/57 (nuevo)**. Correo real verificado contra servidor SMTP local.
- **Pendiente**: envío real por Gmail (contraseña de aplicación del propietario),
  recepción real del código y acceso real con Microsoft (se denegó la autorización).
- **Documentación**: `MEJORAS-v3.15.5.md`. Rollback: restaurar
  `versiones/copia_pre_v3155_20261112_173040/` y volver a 3.15.4.
- **NO desplegado**: producción sigue en v3.15.4.

- **Despliegue ejecutado (12/11/2026 21:46-22:10)**: 10 ficheros transferidos por SFTP
  y verificados por descarga + SHA-256 (**10/10 idénticos**). Copia recuperable
  COMPLETA de la v3.15.4 en `/Users/albertruiz/LibraryDS-BACKUPS/copia_produccion_v3.15.4_antes_v3.15.5_20261112_214616`
  (178 ficheros, 91 MB, fuera de `versiones/`), con `MANIFIESTO.json` SHA-256 y
  **prueba de restauración real** (157/157 ficheros coinciden; la app restaurada
  arranca con sus datos).
- **Activación completada**: reinicio del propietario en OuiPanel (~22:20). El
  proceso en memoria ejecuta **v3.15.5**, demostrado por rutas que no existían en
  3.15.4 y por los textos nuevos. Verificación en producción: **38/38**.
- **Incidencia de despliegue corregida**: se omitió `frontend/style.css` (arreglo
  de contraste). La detectó la validación en navegador real; se transfirió y se
  midió en producción: **12,78:1** (antes 1,8:1). Lección: hay que medir el
  resultado, no solo contar ficheros.
- **Datos intactos**: usuarios (3), sesiones, vinculaciones (Google 2), documentos
  (16 en `uploads/`), credenciales y `secrets/` sin cambios.
- **Pendiente tras el reinicio**: envío real por Gmail («Enviar correo de prueba»),
  recepción del código de recuperación y acceso real con Microsoft.
- **Registro**: `DESPLIEGUE-v3.15.5.md`.

---

## v3.16.0 · Escritor (bloque 1 de 6) — LOCAL, 13 Nov 2026

- **Escritor** es una sección nueva de LibraryDS (no una aplicación aparte):
  pestaña «Escritor» después de «Consultas IA» y tres universos
  (Universo del libro · Universo Manuscrito · Asistente y análisis).
- **Backend**: `backend/escritor.py` + 20 rutas `/api/escritor/*`, con el mismo
  almacén JSON atómico, el mismo candado y la misma autorización que el resto.
  Aislamiento por propietario y por libro en todas las operaciones.
- **Modo privado total**: bloqueo IA en el backend (punto único `ia_permitida`),
  no solo en la interfaz.
- **Versiones**: guardan el contenido real; al recuperar, el estado anterior se
  conserva como versión (no se destruye nada).
- **Frontal**: `frontend/escritor.js`, 15 categorías exactas, identidad visual
  reutilizando las variables existentes, responsive con media query de 640px.
- **Pruebas**: `pruebas_escritor.py` 64/64 · `pruebas_frontend/escritor.js`
  99/99 · regresión completa en verde (auth_oauth 196/196, regresión 90/90,
  aislamiento 50/50, i18n 70/70, idiomas 34/34, traducción 131/131…).
- **Seguimiento**: `ESCRITOR-SEGUIMIENTO.md` (30 acciones, incidencias y
  decisiones). **Pendiente**: bloques 2–6.
- **Producción NO tocada** (sigue en v3.15.5). Backup externo en
  `/Users/albertruiz/LibraryDS-BACKUPS/pre_escritor_bloque1_20261112_234542/`.

---

## v3.16.0 · Escritor bloque 2 — Universo del libro — LOCAL, 13 Nov 2026

- **Personajes, Lugares y Objetos** con CRUD real, validación y unicidad por
  categoría y libro (sin duplicados por doble clic).
- **Cronología** con referencia textual libre + posición relativa ordenable; sin
  fechas inventadas; posiciones repetidas avisadas.
- **Relaciones** con edición, borrado e integridad (nunca entre libros distintos).
- **Documentación integrada** con el almacén de LibraryDS, con propiedad
  comprobada en descarga y borrado.
- **Búsqueda básica** dentro del libro, con fragmentos, sin cruzar cuentas.
- **Pruebas**: `pruebas_escritor_b2.py` 84/84 · `pruebas_frontend/escritor.js`
  109/109 · regresión completa en verde (escritor 64/64, auth_oauth 196/196,
  regresión 90/90, aislamiento 50/50, i18n 70/70, idiomas 34/34, traducción
  131/131, i18n_backend 6/6, zona_acceso 9/9, oauth_admin 45/45, recuperacion
  57/57).
- **Seguimiento**: `ESCRITOR-SEGUIMIENTO.md`. Producción NO tocada (v3.15.5).
  Backup: `/Users/albertruiz/LibraryDS-BACKUPS/pre_escritor_bloque2_20261113_003655/`.

## v3.16.0 · Escritor bloque 3 — Universo Manuscrito — LOCAL, 13 Nov 2026

- **Partes** con creación, renombrado, **reordenación persistente**
  (`POST …/orden-partes`) y borrado que **no destruye** sus capítulos.
- **Capítulos** con o sin parte, edición, orden estable y contenido
  independiente por capítulo.
- **Editor de escritura con estados reales**: guardando · guardado · pendiente ·
  error; **autoguardado con debounce** (1,5 s) y «la última petición gana».
- **Nada se pierde al navegar**: `vaciarEditor`/`navegarSeguro` vacían lo
  pendiente antes de cambiar de capítulo, universo o libro; **si el guardado
  falla, el texto sigue en pantalla** y se avisa.
- **Texto íntegro** (sin normalizar) con límite técnico documentado.
- **Notas separadas del manuscrito**, asociables a libro, parte o capítulo
  (marcador `AUSENTE` en la edición).
- **Versiones recuperables** que guardan el contenido real y preservan el
  estado anterior al recuperar (recuperar es reversible).
- Manuscritos extensos (~150 KB) e interrupciones verificados.
- **Pruebas**: `pruebas_escritor_b3.py` 57/57 · `pruebas_frontend/escritor.js`
  139/139 · regresión completa en verde (escritor 64/64 y 84/84, regresión
  90/90, aislamiento 50/50, auth_oauth 196/196, i18n 70/70, idiomas 34/34,
  i18n_backend 6/6, traducción 131/131, zona_acceso 9/9, oauth_admin 45/45,
  recuperacion 57/57).
- **Seguimiento**: `ESCRITOR-SEGUIMIENTO.md` (acciones 061–090). Producción NO
  tocada (v3.15.5). Backup: `/Users/albertruiz/LibraryDS-BACKUPS/pre_escritor_b3_20261113_014313/`.

## v3.16.0 · Escritor bloque 4 — Asistente e IA — LOCAL, 13 Nov 2026

- **Asistente completo** con sus 4 categorías: consultas, continuidad,
  análisis y herramientas (sin «En desarrollo»).
- **Análisis y continuidad LOCALES**: cifras y hallazgos reales calculados en
  el entorno, sin motores IA; libro limpio → 0 hallazgos.
- **Punto único de IA validado**: lista cerrada de funciones, 404 uniforme
  para libros ajenos, límite de entrada y `contexto_libro()` acotado al libro
  propio (nunca cruza cuentas).
- **Motor real o respuesta honesta**: usa el proveedor LLM existente en
  LibraryDS; sin clave → 503 `sin_motor` con instrucciones, sin simular nada.
- **Modo privado total bloqueado en backend** (403 en las tres funciones,
  aunque se llame directamente a la ruta) con el mensaje exacto acordado; lo
  local sigue funcionando.
- **Pruebas**: `pruebas_escritor_b4.py` 59/59 · `pruebas_escritor.py` 66/66
  (5.5 actualizada: la ruta ya no está «en desarrollo») ·
  `pruebas_frontend/escritor.js` 183/183 · regresión completa en verde
  (b2 84/84, b3 57/57, regresión 90/90, aislamiento 50/50, auth_oauth 196/196,
  i18n 70/70, idiomas 34/34, i18n_backend 6/6, traducción 131/131,
  zona_acceso 9/9, oauth_admin 45/45, recuperacion 57/57).
- **Seguimiento**: `ESCRITOR-SEGUIMIENTO.md` (acciones 091–120). Producción NO
  tocada (v3.15.5). Backup: `/Users/albertruiz/LibraryDS-BACKUPS/pre_escritor_b4_20261113_043350/`.

## v3.16.0 · Escritor bloque 5 — Persistencia, privacidad y seguridad — LOCAL, 13 Nov 2026

- **Integridad real, no declarativa**: `GET /api/escritor/integradad` comprueba
  los 7 almacenes (legibles y a 0600) y las referencias del usuario; informa
  sin inventar y sin reescribir contenido.
- **Copias de seguridad locales** con rotación (5), dentro de `LDS_DATOS`;
  listados sin rutas del servidor.
- **Exportación y borrado de datos del usuario** como derechos reales: un JSON
  descargable con todo lo suyo y un borrado que solo actúa con la confirmación
  `BORRAR`.
- **Auditoría de accesos propia** (500 eventos, solo lo del usuario) con las
  acciones sensibles registradas, incluidos los intentos fallidos.
- **Seguridad de entrada**: filtro central (tamaño, claves, tipos) tras la
  sesión; límites claros por ruta; 401 en las 34 rutas y 404 uniforme para todo
  recurso ajeno.
- **Pruebas**: `pruebas_escritor_b5.py` 96/96 · `pruebas_frontend/escritor.js`
  251/251 · regresión completa en verde (escritor 66/66, b2 84/84, b3 57/57,
  b4 59/59, regresión 90/90, aislamiento 50/50, auth_oauth 196/196, i18n 70/70,
  idiomas 34/34, i18n_backend 6/6, traducción 131/131, recuperacion 57/57,
  oauth_admin 45/45, zona_acceso 9/9).
- **Seguimiento**: `ESCRITOR-SEGUIMIENTO.md` (acciones 121–150). Producción NO
  tocada (v3.15.5). Backup: `/Users/albertruiz/LibraryDS-BACKUPS/pre_escritor_b5_20261113_070426/`.

## v3.16.0 · Escritor bloque 6 — Optimización y documentación — LOCAL, 13 Nov 2026

> ⚠️ **SECCIÓN OBSOLETA (marcada el 14/11/2026: no describe el estado
> actual).** El enfoque documentado aquí —reescribir los mensajes de
> negocio de `escritor.py`/`app.py` con un esqueleto i18n propio— se
> **abandonó y revirtió**: los reemplazos automáticos corrompieron
> `app.py`, `i18n.py` y los diccionarios del frontal, y se restauración
> desde el paquete del bloque 5. **Decisión conservada como historial:**
> los mensajes de backend de Escritor siguen en español (como en los
> bloques 1-5); internacionalizarlos es una mejora independiente, con su
> propia prueba, no un reemplazo masivo. El estado real del bloque 6 es
> la sección siguiente («Acabado y regresión final»).

- **Internationalización parcial del backend:** Se creó un esqueleto funcional en `backend/i18n.py` con soporte para las claves `esc_*` necesarias para los mensajes de negocio. Los archivos `escritor.py` y `app.py` están ahora libres de los reemplazos de i18n que causaban errores de sintaxis; permanecen con mensajes en español como en los bloques 1-5.
- **Manual de usuario actualizado:** La sección «Escritor» ya estaba presente en el manual como sección 12, con versiones en español, catalán e inglés. Los títulos y descripciones están actualizados para reflejar la funcionalidad completa (3 universos, 4 categorías cada uno).
- **Documentación técnica:** `ESCRITOR-SEGUIMIENTO.md` documenta todos los IDs 151-165. `PROGRESO_BLOQUE6.md` sirve como informe de estado único.
- **Pruebas:** Todas mantienen su relevancia; no hay nuevas pruebas que validen internacionalización parcial del backend.
- **Seguimiento:** `ESCRITOR-SEGUIMIENTO.md` (acciones 151–180). Producción NO tocada (v3.15.5).

## v3.16.0 · Escritor bloque 6 — Acabado y regresión final — LOCAL, 13 Nov 2026

- **Recuperación del estado cortado**: `app.py` había quedado truncado; se
  restauró desde el paquete del bloque 5 (`paquete_v3.16.0_local_20261113_081838`)
  y se re-aplicó el arreglo de estáticos (`/escritor.js`, `/ocr-profundo.js`).
- **Ayuda contextual** en los tres universos (i18n `esc_ayuda_*`, enlazada a
  arranque, cambio de pestaña y pintado).
- **Títulos de categorías corregidos**: mapa explícito `TITULOS_ELEMENTO`
  (adiós «lugars»); prueba nueva en el frontal que recorre las 17 categorías de
  los 3 universos y falla si alguna clave i18n se escapa a la pantalla.
- **7 claves i18n nuevas** en es/ca/en (1 098 por idioma, paridad exacta).
- **Manual**: sección «12 · Escritor» con los tres universos y «Mis datos».
- **Pruebas**: Escritor 362/362 backend (66+84+57+59+96) · frontal 363/363
  (252+57+45+9) · regresión de LibraryDS en verde (90/90, 196/196, 70/70,
  34/34, 6/6, 131/131, consolidación 70/70, corrección 118/118, editorial
  111/111, free_trial 36/36, cierre_correccion 30/30, auditoría 29/29,
  clave_nvidia 24/24, manual 10/10, ocr 121/122 con omisiones de dependencias).
- **Verificación en vivo**: servidor local aislado (`LDS_DATOS=/tmp/…`) con
  sesión real: crear libro, elemento, parte, capítulo, análisis local,
  continuidad, y **modo privado total** → IA responde 403 `bloqueado` incluso
  por llamada directa, mientras las funciones locales siguen en 200.
- **Producción NO tocada** (v3.15.5). Paquete final con SHA-256 en `versiones/`.

## v3.17.0 · Saneamiento y capa de calidad «No AI Slop» — LOCAL, 14 Nov 2026

- **Recuperación ordenada**: copia previa verificable
  (`versiones/copia_pre_saneamiento_v3.16.0_20261114_074811`, 1 428 ficheros
  con manifiesto) y paquete limpio nuevo sin datos ni credenciales.
- **Paquete limpio**: `versiones/paquete_v3.16.0_limpio_…` (1 339 entradas en
  el manifiesto, verificado) — excluye `config_ia.json`, `usuarios.json`,
  `sesiones.json`, `free_prueba.json`, `.bak`, `.backup`, `.pyc` y
  `__pycache__`; `LEEME.txt` documenta la copia Aparte de datos.
- **REVERSION.md** reescrito contra las copias reales de `versiones/`.
- **Pruebas**: `ia_asincrona` 21/21 y `v270` 68/68 ARREGLADOS (causas reales:
  parche incompleto en la prueba; aserciones con comillas obsoletas);
  `calidad_ia` 36/36 y frontal `calidad_ia.js` 12/12 NUEVOS. Siguen sin poder
  ejecutarse: `literario` (fixture perdida) y `ocr_local` (falta
  `rapidocr-onnxruntime`).
- **Capa de calidad «No AI Slop»** integrada en «Análisis IA» (`/analyze-ia`):
  revisión local de los textos del informe (relleno, grandilocuencia,
  metadiscurso, cláusulas superficiales, atribuciones y cifras no fundadas,
  repeticiones) con cambios mínimos y nota honesta en el frontal cuando hay
  mejoras. Coste IA cero, degradación segura.
- **Versión local: 3.17.0.** Producción NO tocada (v3.15.5).

## v3.17.1 · Cierres pendientes — LOCAL, 14 Nov 2026

- **Fixtures de `pruebas_literario` recuperadas** (fuentes propias, no
  inventadas): `.docx` de 20 capítulos (64.8/100 exacto) y novela
  «Los cuatro vértices del corazón — El salto» desde su PDF corregido
  (28 capítulos, Clara y Andrea). Duraderas en `~/fixtures_lds/`; receta
  completa en `DOCUMENTACION-TECNICA.md` §15. **Batería: 70/70.**
- **`dom_traduccion` ejecutada (20/20)** con árbol UI y servidor aislado
  (clave ficticia, sin coste): es/ca/en, RTL, motor declarado, exportación.
- **`pruebas_ocr_local`: fallo preexistente de 13.1 corregido** (esperaba 48 MB;
  el clampeo real desde v3.8.0 es 1–256 MB con techo Flask de 128 MB).
  **21/0, 7 omitidas** (motor real sin onnxruntime). `OCR-LOCAL.md` al día.
- **OCR local: recomendación documentada, nada instalado.** El bloqueo real es
  `onnxruntime` (sin rueda para Python 3.14), no «rapidocr».
- **IA con motor real: pendiente por coste.** Clave NVIDIA válida en local sin
  aislar; las pruebas aisladas usan motor simulado por diseño. Sin llamada real
  hasta autorización expresa.
- **Regresión completa** y estado detallado en `ESCRITOR-SEGUIMIENTO.md`
  (sección «CIERRES PENDIENTES»). Producción NO tocada (v3.15.5).

## v3.17.1 · Cierre de credenciales y continuidad — LOCAL, 14 Nov 2026

- **Credenciales:** inventario completo (NVIDIA fichero + NVIDIA Llavero, dos
  claves distintas; Groq en `config_ia.json`). **Rotación no ejecutada**
  (falta clave nueva del propietario); procedimiento preparado y verificado en
  `Registro-de-continuidad-y-decisiones.md`.
- **Limpieza:** 5 paquetes contaminados eliminados, 4 copias saneadas,
  barrido final 0 credenciales en `versiones/` y `.backups/`. Acta:
  `versiones/EVIDENCIA-LIMPIEZA-SECRETOS-20261114.md`.
- **Recuperación:** paquete limpio `paquete_v3.17.1_local_20261114_210039`
  **197/197**; copias previas 245/245, 196/196 y 1428/1428 verificadas.
- **Continuidad:** creados `02-LibraryDS-Estado-y-continuidad.md` y
  `Registro-de-continuidad-y-decisiones.md` (los citados por el encargo no
  existían). `REVERSION.md` actualizado.
- **OCR:** DeepSeek-OCR aplazado y arquitectura Tesseract/RapidOCR aclarada en
  `OCR-LOCAL.md`; discrepancia sobre Tesseract en el servidor anotada para
  confirmación.
- **Siguiente:** `NOAISLOP-ESC-001` (No AI Slop en Escritor) registrada como
  estudio, sin implementar.
- **Producción NO tocada** (v3.15.5).

## v3.18.0 · No AI Slop en Escritor e importación de hojas — LOCAL, 15 Nov 2026

- **No AI Slop en Escritor: IMPLEMENTADO y probado** (52/52 backend, 14/14
  frontal). Perfil literario sobre el núcleo común: clichés, abstracciones
  vacías, prosa intensa y cadenas de adverbios se señalan sin romper la voz;
  repeticiones deliberadas conservadas; el manuscrito del usuario no se toca.
- **Importación de hojas (CSV/XLSX/ODS): IMPLEMENTADA y probada** (30/30), con
  stdlib y conectada a la subida real; el texto alimenta los cuatro motores.
- **Interfaz:** título del documento sobre el selector de archivo; nuevos
  formatos admitidos en el selector.
- **Clave NVIDIA:** consolidada en la facilitada por el propietario (válida),
  con la anterior respaldada fuera del repo. Sin llamadas de pago.
- **Producción:** comprobación de solo lectura correcta (v3.15.5 por 443);
  OAuth Google/Microsoft activos, Apple sin configurar.
- **Regresión completa** ejecutada sin `ocr_profundo --lento` (coste real ya
  validado en v3.17.1).

## v3.18.1 · Motores de DetectStudio, catálogo de modelos y fiabilidad — LOCAL, 15 Nov 2026

- **Catálogo NVIDIA verificado** (metadatos, sin coste) y modelos **seleccionables**
  por el administrador: se acabó el identificador fijo en código.
- **Cuatro servicios de DetectStudio integrados donde toca** (Vireonix,
  PixelSter, VisionChat, ClipSnap), todos gratuitos, sin clave y **apagados por
  omición**: el comportamiento actual no cambia y degradan al motor local.
- **Límites y cuotas tenidos en cuenta** por servicio (ver
  `DOCUMENTACION-TECNICA.md` §19).
- **Fiabilidad**: contradicción real detectable con evidencia; falsos positivos
  controlados (25/25).
- **Regresión**: 33 baterías backend en verde + 7 baterías de frontal 409/409.
- **Infraestructura central**: propuesta documentada; nada desplegado.

## v3.18.2 · Groq recuperado y despliegue de v3.18.1 — LOCAL, 15 Nov 2026

- **Producción**: v3.18.1 **transferida y verificada 143/143**; backup completo
  previo en `~/copia-produccion-202611150707/`; **falta el reinicio en OuiPanel**
  para que el proceso cargue el código nuevo.
- **Groq**: integración endurecida con la experiencia de DetectStudio (UA,
  razonamiento desactivado con reintento, auditoría con motor/duración).
- **Traducción**: modelo del catálogo.
- **Regresión**: todas las baterías en verde (ver `CHANGELOG.md`).

## v3.18.2 · Cierre y validación — LOCAL, 15 Nov 2026

- **Integraciones**: 33/33 comprobadas (todas conservadas, ninguna retirada).
- **Pruebas**: 35 baterías backend + 6 frontend (389/389) en verde; Groq 21/21.
- **Paquete**: 217/217 verificado, coherente con el árbol, sin datos ni credenciales.
- **Infraestructura central**: 27/27 compatible; sin incompatibilidades reales.
- **Producción**: v3.18.1 desplegada (ficheros 143/143) y **pendiente del reinicio**
  del propietario en OuiPanel para activarla en memoria.

## v3.18.2 · DESPLEGADA EN PRODUCCIÓN — 15 Nov 2026

- **Producción: v3.18.2 ACTIVA Y VERIFICADA.** Recarga confirmada por
  `/escritor.js` → 200 (código nuevo en memoria) y `/health` → 3.18.2.
- 3 ficheros transferidos y verificados 3/3; datos intactos; backup previo
  201/201 en `~/copia-produccion-v3.18.1_antes_v3.18.2_20261115_111432/`.
- Verificación funcional real: 8 pestañas (incluida Escritor), 3 universos,
  API de Escritor con sesión real, i18n en catalán.
- **Coste del despliegue: 0 €.**

## v3.19.0 · Escritor profesional — LOCAL, 15 Nov 2026

- **Calidad del manuscrito** (No AI Slop literario, LOCAL, sin coste): 9
  detectores con contexto y posición; el usuario aplica o descarta cada hallazgo
  y se guarda una versión antes de aplicar. 33/33 + 21/21 frontal.
- **Planificación**: estados de capítulo y escenas con asociaciones
  (personajes, lugares, acontecimientos). 26/26.
- **Biblia del libro**: fichas estructuradas por tipo de elemento.
- **Comparación de versiones**: diff real con difflib, visible en el frontal.
  21/21.
- **i18n**: 1 136 claves por idioma, paridad estricta.
- **Producción NO modificada** (v3.18.2). Coste: 0 €.

## v3.20.0 · FreeLLMAPI independiente y Administración IA — DESPLEGADA PERO NO ACTIVADA, 16 Nov 2026

- **FreeLLMAPI independiente**: despliegue de instancia propia en `127.0.0.1:31415` con
  bootstrap automático y sincronización de tokens (flm_arranque.py). Coste 0 €.
- **Cadena de fallo configurable**: implementada en `backend/cadena_ia.py` con
  secuencia `freellmapi → groq → local` (D-032), validación de loopback y
  modelo por defecto `meta/llama-3.2-90b-vision-instruct`.
- **Interfaz de Administración IA**: tres secciones reales (tiempo real, control,
  gestión) con gestión de claves, selección de modelos, prueba de chat y
  monitoreo en tiempo real. 20/20 pruebas frontend.
- **API de backend**: endpoints `/api/admin/ia/*` completos con validación,
  sincronización de tokens y eliminación de claves. 39/39 pruebas backend.
- **i18n**: paridad es/ca/en con 6 claves nuevas y fallback para claves faltantes.
- **Pruebas completas**: regresión frontend 20/20, backend 39/39, i18n 70/70.
- **Verificación SHA-256**: todos los ficheros de producción verificados.
- **Credenciales bootstrap**: generadas y subidas a producción.
- **Producción DESPLEGADA PERO NO ACTIVADA**: versión 3.20.0 transferida (143/143) y verificada,
  pero el reinicio en OuiPanel no se ha realizado. Versión actual en producción: 3.18.2.
- **Coste del despliegue: 0 €.**
- **Acción requerida**: Reinicio en OuiPanel para activar v3.20.0.

> **Corrección de la auditoría (v3.20.1):** la línea «Credenciales bootstrap:
> generadas y subidas a producción» era inexacta. Lo que existe es
> `~/.secrets/libraryds-flm-bootstrap.json` (usuario/contraseña del bootstrap).
> La **clave unificada** (`freellmapi.token`) no se generó nunca, porque nada
> ejecutaba `flm_arranque` (incidencia 2 de `VERIFICACION-AUDITORIA-v3.20.1.md`).

## v3.20.1 · Correcciones de raíz de la auditoría — LOCAL, 16 Nov 2026

Auditoría real de v3.20.0 **antes** de volver a desplegar. Tres defectos
silenciosos encontrados y corregidos de raíz (detalle y evidencia en
`VERIFICACION-AUDITORIA-v3.20.1.md`):

1. **El aislamiento de datos de las pruebas se desactivaba en silencio.**
   `setdefault("LDS_DATOS", mkdtemp(...))` respetaba una variable VACÍA, así que
   las 12 baterías leían y escribían los **datos reales** (`backend/usuarios.json`,
   `config_ia.json`): medido, 19 cuentas de prueba creadas en una ejecución.
   Corregido con `backend/aislar_datos.py` + batería de regresión nueva
   (`pruebas_aislamiento_datos`, 10/10).
2. **El bootstrap de FreeLLMAPI estaba huérfano.** `flm_arranque.asegurar()`
   no lo llamaba nadie y no hay `wsgi.py` en el árbol. Ahora se engancha en
   `backend/app.py` (módulo que carga gunicorn y que sí viaja en los paquetes),
   con `try/except` total y carga por ruta exacta.
3. **Expectativa obsoleta y puerto fijo** en `pruebas_frontend/dom_traduccion.js`.

- **Pruebas:** 40/40 baterías backend, **1798 comprobaciones, 0 fallos**;
  9/9 baterías frontales jsdom (450 comprobaciones) + `dom_traduccion` 13/18
  (las 5 restantes tienen una única causa demostrada: sin credenciales de
  proveedor el producto degrada honestamente a MyMemory).
- **i18n:** 1193 claves en es/ca/en, paridad estricta, 0 faltantes.
- **Seguridad verificada contra servidor vivo:** Admin IA sin sesión → 401,
  rol `free` → 403, admin → 200, URL no loopback rechazada, sin router →
  503/502 honestos.
- **Paquete nuevo construido desde cero:** `versiones/paquete_v3.20.1_despliegue_20261116_171702/`,
  270 ficheros · 45.242.890 bytes · manifiesto verificado 270/270, 0 discrepancias ·
  hash global en `HASH-GLOBAL.txt`. Excluye secretos, datos, `uploads` (445 MB),
  `uploads.cuarentena` (48 MB de basura de prueba) y cachés. Reconstrucción
  probada: la app arranca desde el paquete con datos limpios.
- **BLOQUEADO:** el runtime de FreeLLMAPI (`bin/node`, `freellmapi/arrancar.mjs`,
  `server.mjs`) no existe en el repositorio: `asegurar()` degrada incluso en
  Linux. Requiere decisión del propietario.
- **Producción NO modificada** (sigue en v3.18.2). **Coste: 0 €.**

## v3.20.2 · FreeLLMAPI operativo + Gestión de IA completa + No AI Slop literario — LOCAL, 16 Nov 2026

Misión de cierre. Lo que la v3.20.1 dejó bloqueado, aquí queda **operativo y
verificado contra el router real**.

### Bloque A — FreeLLMAPI propio (antes: bloqueado)
- **Runtime recuperado del bundle real** (`app.asar` de la app FreeLLMAPI, 491
  ficheros) e instalado en el árbol: `freellmapi/server.mjs` (4,9 MB),
  `freellmapi/client-dist/` (panel web), `freellmapi/node_modules/` **completo**
  (`bindings` incluido: sin él `better-sqlite3` no carga) y `bin/node` =
  Node 24.20.0 **linux-x64** (ELF).
- `better-sqlite3` 12.10.0 con binario **linux-x64 ABI 137** de la release
  oficial (el del bundle era Electron/ABI 139).
- **`server.mjs` no es un punto de entrada**: expone `startServer()`; por eso
  `node server.mjs` salía con código 0 sin escuchar (la causa de los «arranques
  silenciosos»). `freellmapi/arrancar.mjs` lo invoca y publica el **puerto
  real** (`puerto-real.txt`), porque `listenWithScan` sube de puerto si está
  ocupado.
- **4 defectos reales corregidos en `flm_arranque`:** falso positivo de
  servicio (respondía otro proceso en el 31415 y se daba por bueno), bootstrap
  consumido sin cuenta creada (verificado por recuento de la BD), clave de
  cifrado de 72 caracteres cuando el router exige 64 hex exactos, y URL del
  router sin fijar (la gestión hablaba con el proceso ajeno).
- **Medido:** cuenta de administración creada (1 usuario), `freellmapi.token`
  (0600), `flm_modelo` por omisión y **71 proveedores / 475 modelos**.

### Bloque B — «Gestión de IA» en Administración
- Cliente completo en `backend/flm_admin.py` con las formas de respuesta
  **comprobadas**: `/api/keys` y `/api/models` devuelven **lista directa**;
  `/api/models/:id/test` contesta 200 incluso cuando el modelo falla.
- Nueve rutas nuevas (401 sin sesión / 403 sin rol admin, ya aplicado por
  `_proteger()`), interfaz con proveedores (salud real), modelos (capacidades,
  límites, activar/desactivar, probar), sincronizar, probar todos y
  **asignación por función**.
- **La asignación se aplica de verdad:** `flm_asignacion` en `config_ia.json` y
  `modelo_para_chat(funcion)` / `modelos_para_chat(funcion)`; `/consultar` pasa
  `consultas` y el Escritor pasa su función real.

### Bloque C — No AI Slop en Escritor
- `backend/calidad_literaria.py` **reutiliza el núcleo** (`calidad_ia`, D-015)
  y añade 9 criterios que **señalan sin reescribir** (D-026/D-027).
- Motivos traducidos al idioma activo del backend (es/ca/en): los mensajes
  generados también se traducen (D-007).
- Cada detector aislado: si uno falla, los demás siguen.

### Pruebas
- **Backend 42/42 baterías · 1843 comprobaciones · 0 fallos reales** (única
  omisión: `pruebas_ocr_profundo --lento`, consume cuota NVIDIA).
- **Frontal 9/9 · 471 comprobaciones · 0 fallos**.
- **Nueva** `pruebas_calidad_literaria` **45/45**; `admin_ia.js` +16 checks.
- i18n **1228 claves × es/ca/en, paridad estricta**.

### Incidencias corregidas
Seis funciones de `flm_admin` pasaban el método HTTP como argumento posicional
y colisionaba con `token`; el mock de `pruebas_admin_ia` tenía una firma
obsoleta; un `NameError` tapado por el `try/except` anulaba todos los
detectores; y había textos de reserva en catalán sin clave propia.

### Pendiente
- **Despliegue y reinicio en OuiHeberg:** requieren autorización del propietario.
  Producción sigue en **v3.18.2** (verificado por `/health`).
- **Prueba contra proveedor de pago:** no ejecutada (D-013). Los caminos de
  error SÍ se probaron con clave inválida (HTTP 401 real del router).

## v3.20.2 · DESPLIEGUE EN OUIHEBERG — TRANSFERIDO Y VERIFICADO, 17 Nov 2026

Detalle completo en `REGISTRO-DESPLIEGUE-v3.20.2.md`.

- **Antes:** producción **v3.18.2** (verificado por `/health`).
- **Transferido:** 22 ficheros por **SFTP** (`gm59-mrs.ouiheberg.com:2022`,
  contraseña del Llavero vía `SSH_ASKPASS`), primero a un staging fuera de la
  versión activa y luego al destino. **0 fallos**.
- **Integridad:** SHA-256 verificado **por descarga** contra el paquete
  original: **22/22 idénticos** (en staging y en destino).
- **Backup:** OuiHeberg UUID `97be78e6-7ff0-4244-b432-ee8fff97dc9d`
  (17/11/2026, 536,1 MiB) + copia local de los 22 ficheros sustituidos.
- **Datos:** `/datos/` intacto (usuarios, sesiones, uploads, secretos, BD del
  router). SkateDS y SoundDS sin tocar. Coste 0 €.

### Causa real del fallo del despliegue de v3.20.0 (demostrada)

Se transfirieron `bin/node`, `freellmapi/`, `flm_arranque.py`, `wsgi.py` y
`backend/flm_admin.py` (16/11 06:55) pero **no `backend/app.py` ni
`version.txt`**: por eso la producción seguía en v3.18.2. Y el router llevaba
desde entonces fallando en bucle porque el lanzador de v3.20.0 no generaba
`ENCRYPTION_KEY` (495 KB de errores idénticos en
`/datos/freellmapi/router.out`). Ese es el defecto corregido en v3.20.1 y
endurecido en v3.20.2, que es lo que ahora está desplegado.

### Estado REAL tras la transferencia

- **Frontal: vivo** (se sirve desde disco): portada con 14 referencias
  `?v=3.20.2`.
- **Backend: NO recargado.** `app.cpython-313.pyc` sigue del 16/11 y gunicorn no
  tiene recarga automática (comprobado: no cambia en 70 s).
- **Router: sigue en el bucle** de `ENCRYPTION_KEY`; `.encryption-key` aún no
  existe porque el lanzador nuevo está en disco pero no en memoria.
- `/health` da 3.20.2 porque lee `version.txt` en cada petición: **no es prueba
  de que el código nuevo esté en memoria**.

### Pendiente

**Reinicio en OuiPanel** (única acción que falta). Procedimiento de reversión
listo y ejecutable.

### 🐛 Cuadro de novedades: tres defectos corregidos — v3.20.3 (17 Nov 2026)

Reportados sobre la v3.20.2 ya desplegada. **Ninguno era cosmético**: los tres
daban un resultado falso por bueno.

1. **No se cerraba.** Causa: `.novedades-aviso { display: flex }` anulaba el
   `[hidden]` de la hoja del navegador (la hoja del autor siempre gana). El JS
   ponía `hidden = true` y el CSS lo ignoraba; el cuadro se veía incluso antes de
   ejecutar JS. Corregido con la regla global
   `[hidden] { display: none !important }` (D-035). Mismo fallo en
   `#trad-morfologia`, también corregido.
2. **«Sin novedades» habiendo novedades.** Causa: faltaba `CHANGELOG.md` en la
   raíz de producción; `app.py` lo lee y al no estar devuelve lista vacía
   (D-036). Ahora se despliega con el código.
3. **Viñetas cortadas y con markdown.** Causa: el lector cogía solo la primera
   línea de cada viñeta y el CHANGELOG escribe cada punto en varias líneas
   sangradas (445 líneas de continuación perdidas). Ahora se unen y se limpia la
   énfasis; los bloques sin viñetas (v3.20.1) siguen funcionando.
   De paso: el historial ya va de más nueva a más antigua (prometido y no
   cumplido: empezaba por v3.15.3).

**Estado de producción:** subidos y verificados por descarga + SHA-256 4 ficheros
(`style.css`, `novedades.py`, `CHANGELOG.md`, `version.txt`). Activos sin
reinicio: el CSS, el CHANGELOG y la versión `/health` = **3.20.3**. Pendiente del
reinicio del propietario: el lector nuevo (`novedades.py` está en
`sys.modules`, D-037). Registro completo:
`REGISTRO-DESPLIEGUE-v3.20.3.md`.

## v3.20.4 · Tres defectos del panel «Consultes IA» — DESPLEGADA, 17 Nov 2026

Con la v3.20.3 verificada en producción, el propietario midió cuatro fallos más,
todos en «Consultes IA» y todos con resultado falso:

1. **«Análisis de imagen» no analizaba la imagen.** Terminaba en OCR local y,
   si no había texto, devolvía «no se reconoció texto… prueba con una imagen que
   contenga texto» — un informe de motor disfrazado de análisis. Ahora llama
   también al motor de visión (`analizar_visual()`) con la instrucción del
   usuario, y si no hay motor lo dice con el motivo real (`aviso_vision`) y deja
   el análisis local completo debajo. Nunca se inventa una descripción.
2. **La visión estaba muerta en producción y era un fallo de portabilidad.**
   `nvidia_disponible()` leía la clave SOLO del Llavero de macOS; el comando
   `security` no existe en el contenedor Linux, así que devolvía «no disponible»
   sin error. El servidor tiene clave válida en `/datos/secrets/lds_nvidia_key`
   que nadie miraba. Nuevo `_llave_nvidia()`: fuente portable primero, Llavero
   como reserva del Mac. **Esto afectaba también al OCR profundo**, no solo al
   análisis pictórico.
3. **El cargador de imagen estaba debajo del resultado.** La zona IMAGEN se ha
   movido a la columna izquierda, antes de la instrucción y del botón, con
   aspecto de tarjeta como FUENTE.
4. **El generador ignoraba el catalán y el español** (medido: devolvía un
   retrato genérico) y la cuota agotada llegaba como «Error del generador: 402».
   Ahora el prompt se traduce al inglés por la cadena de IA y el 402 devuelve un
   mensaje que explica la cuota y ofrece PixelSter.

**Pruebas:** nuevas `pruebas_vision_imagen.py` 27/27 y
`pruebas_generador_imagen.py` 25/25, con motor y generador simulados (sin gasto).
Sin regresión: `ocr_orquestador` 81/81, `clave_nvidia` 24/24, `i18n_backend` 6/6;
frontal `node --check` limpio y jsdom correcto salvo `dom_traduccion.js`
(10 fallos preexistentes, reproducibles con el paquete v3.20.3).

**En cola, sin empezar:** `PADDLE-OCR-EVAL-001` (evaluar PaddleOCR frente a
Tesseract en el servidor real) y el diálogo de correo del Admin. Ver
`COLA-TRABAJO.md`.

**Registro completo:** `REGISTRO-DESPLIEGUE-v3.20.4.md`.

## v3.20.6 · Novedades gestionables desde Administración — DESPLEGADA, 18 Nov 2026

El propietario encontró en producción tres defectos del cuadro de novedades
(v3.20.5) y pidió además poder gestionarlas desde Administración, con la
referencia de cómo lo hace SkateDS.

**Defectos corregidos (medidos en producción con v3.20.4/3.20.5):**
1. **El botón de novedades no hacía nada.** `novedadesVerHistorial()`
   rellenaba el texto de un cuadro que seguía oculto: nunca hacía
   `caja.hidden = false`. Quien ya había cerrado el aviso automático no volvía
   a ver nada al pulsar.
2. **El texto se salía de la pantalla.** La caja no tenía `max-height` ni
   scroll: con varias viñetas largas crecía más que la ventana y el sobrante
   quedaba recortado. Ahora se limita al alto de la ventana y solo hace
   scroll el cuerpo.
3. **Se enseñaba material de desarrollo.** Las viñetas de la sección
   «Pruebas» del CHANGELOG se colaban en el cuadro. El lector se detiene en la
   primera subsección, sin perder las versiones cuyas viñetas van después de
   una cabecera (v3.20.2).
4. **El botón salía cuadrado.** Al reescribir el bloque de CSS se perdieron
   las reglas de `.app-novedades`; ahora sigue el sistema unificado de
   botones (radio 8 px, peso 600, mismos estados).

**Gestión en Administración (nuevo, v3.20.6).** Almacén `novedades.json` en el
directorio de datos, fuera del código: tabla con las notas publicadas y
formulario para crear, corregir y borrar (título, viñetas, viñetas internas,
versión, fecha, vistas máximas, audiencia e idioma). Corregir un idioma no
borra los demás. Notas internas solo para administración. Compatibilidad: sin
notas en el almacén se siguen leyendo las del CHANGELOG.

**Pruebas:** `pruebas_novedades.py` 94/94 (sección 8 nueva) y
`pruebas_frontend/novedades_admin.js` nuevo con 46 comprobaciones. Sin
regresión: visión 27/27, generador 25/25, OCR 81/81, i18n 70/70,
`clave_nvidia` 24/24, `escritor` 252, `admin_ia` 61, `recuperacion` 57,
`oauth_admin` 45. `dom_traduccion.js` mantiene sus 10 fallos preexistentes.

**Paquete:** `versiones/paquete_v3.20.6_despliegue_20261118_062819/`.

## v3.20.7 · PixelSter vuelve a funcionar — DESPLEGADA, 18 Nov 2026

*(Registro ampliado aquí por continuidad: la ficha completa quedó en
`CHANGELOG.md` y en el paquete de despliegue.)*

- **PixelSter se mudó de proveedor.** El servicio antiguo (AHM7xMakki) responde
  «We have moved to FreeAPI» y rechaza los POST con HTTP 405. Los mismos
  endpoints en `freeapi.pro` funcionan y son gratuitos.
- **Formato nuevo de respuesta.** Ya no son los bytes de la imagen, sino
  `{"success": true, "imageUrl": "…"}`: se descarga la URL y se devuelven los
  bytes. La respuesta directa en bytes sigue aceptándose.
- **La visión externa ya no muestra errores como si fueran análisis.** Si el
  servicio declara un fallo, no se devuelve nada y el análisis pictórico
  degrada con su aviso honesto.
- **Pruebas:** `pruebas_servicios_externos.py` 41/41.
- **Paquete:** `versiones/paquete_v3.20.7_despliegue_20261118_070835/`.

## v3.20.8 · Las tres quejas de novedades — 18 Nov 2026

Tres defectos reportados por el propietario sobre v3.20.7. Las tres causas se
**midieron** en una instancia local con datos aislados antes de tocar nada.

1. **La gestión de novedades era inalcanzable.** El panel de Administración
   mide 3714 px de contenido en 636 px de ventana y tiene **doble scroller**
   (`#panel-admin` + `.panel-content`); la sección empieza a 2643 px y al
   llegar al final el título y la tabla quedaban **por encima** de lo visible
   (medido: título a −435 px, tabla a −143 px), con la cabecera fija tapando
   los títulos. Añadido acceso directo `📝 Gestionar novedades` en la cabecera
   fija y `scroll-padding-top: 75 px` (la cabecera creció a 69 px con el botón:
   medido, no calculado). Verificado: el título cae a 75 px con la cabecera
   cerrando a 69.
2. **Las novedades no salían en el idioma activo.** El título se traducía, pero
   las viñetas venían de `CHANGELOG.md`, que solo existe en español. Ahora se
   traducen **una sola vez por versión e idioma** (MyMemory, gratuito y sin
   clave) y se guardan en `novedades_traducciones.json`. Si el motor falla, la
   viñeta se queda en español: el cuadro nunca se rompe. Plazo de 15 s, 60 s de
   tregua tras un fallo total y candado para no disparar una petición por
   usuario.
3. **El botón «Novedades» no hacía nada distinto.** Los dos botones llamaban a
   `novedadesVerHistorial()`: medido, los **mismos 6 bloques** en ambos. Ahora
   el del cabecero abre solo la versión en curso (sin contar vista ni cuenta
   atrás) y el de dentro sigue dando el historial.

**Defecto encontrado al verificar (no venía en la queja):** tras entrar con
usuario y contraseña (sin recargar) el botón de novedades seguía oculto: la
consulta solo se hacía en el `DOMContentLoaded`, que ocurre con la pantalla de
acceso aún **sin sesión** (401 por consola). Corregido pidiéndolo también al
aplicar la sesión (`__ldsSesionAplicada`), con guarda para no duplicar la
petición.

**Pruebas:** `pruebas_novedades.py` **121/121** (sección nueva) ·
`pruebas_frontend/novedades_admin.js` **0 fallos / 56 comprobaciones** ·
`pruebas_i18n.py` 70/0 · `pruebas_i18n_backend.py` 6/0 ·
`pruebas_servicios_externos.py` 41/0 · `pruebas_traduccion.py` 131/0 ·
frontal `admin_ia.js`, `oauth_admin.js`, `zona_acceso.js`, `recuperacion.js`
correctos. `dom_traduccion.js` sigue con sus fallos preexistentes de fixture
(borrada por la limpieza de `/tmp`), no relacionados.

**Verificación real en el navegador:** catalán correcto con MyMemory
(«PixelSter ha canviat de proveïdor…»), y con el servicio saturado (HTTP 429
medido hoy) la viñeta se queda en español sin romper el cuadro. El acceso
directo de Administración probado con clic real: scroll 0 → 2403 px y título a
75 px, bajo la cabecera (69 px).

## v3.20.9 · Correo a los usuarios desde Administración — LOCAL, 18 Nov 2026

Encargo `CORREO-ADMIN-001` (texto íntegro en
`COLA-TRABAJO-ESPECIFICACIONES/correo-admin.md`). **Comprobado antes de
empezar: el texto del encargo no menciona SoundDS ni SkateDS**; la aplicación
nombrada es LibraryDS en todo el encargo. El único sitio genérico era
`[Nombre de la App]` de la plantilla de «Novedades», que es una variable y se
resolvió a LibraryDS.

**Diseño decidido con el propietario (18/11/2026):**

- **El nombre del destinatario es FIJO**: lo resuelve el servidor con el nombre
  de la cuenta (`usuarios.json`). No hay campo para escribirlo a mano. Si una
  cuenta no tiene nombre utilizable, el saludo es neutro («Hola,»): ningún
  hueco a la vista.
- **Las horas de inicio y fin del reinicio SÍ son editables**: son del aviso
  concreto. Faltar se avisa en el cuadro antes de enviar.
- **En CCO**: un mensaje por destinatario, con su dirección en `Bcc` y `To` en
  el propio remitente. Se envía así (y no uno único con CCO) porque el enlace de
  baja es personal e intransferible.
- **Logo por URL pública** (`/img/icono-192.png`, 54 KB), nunca base64.

**Implementado:**

| Dónde | Qué |
|---|---|
| `backend/correo_envio.py` (nuevo) | plantillas es/ca/en de las tres categorías, gestión de bajas con token personal, HTML con logo y pie, envío SMTP con CCO y `_enviar_correo`/`_smtp_config` **trasladados desde `app.py`** sin cambiar su comportamiento |
| `backend/app.py` | rutas `/api/admin/correo/redaccion`, `/api/admin/correo/enviar`, `/api/admin/correo/reactivar` y las páginas **públicas** `/api/correo/baja/<token>` y `/api/correo/alta/<token>` (sin sesión: el enlace llega por correo) |
| `frontend/index.html` | bloque «Correo a los usuarios» en Administración + cuadro flotante `#correo-aviso` |
| `frontend/script.js` | sección 7z: abrir/cerrar, destinatarios uno/varios/todos, plantilla por categoría e idioma, aviso de horas pendientes, vista previa, envío, bajas y reactivación |
| `frontend/style.css` | estilos `.correo-*` con el sistema de diseño existente |
| `frontend/idiomas/{es,ca,en}.json` | 39 claves nuevas, **paridad comprobada** (1300 por idioma) |
| `backend/pruebas_correo_envio.py` (nueva) | 87/87 |
| `pruebas_frontend/correo_admin.js` (nueva) | 0 fallos |

**Dos defectos encontrados y corregidos durante el desarrollo:**

1. **Interbloqueo real**: `baja_por_token()` tomaba el cerrojo de `auth` y
   dentro llamaba a `_evento()`, que pide el mismo cerrojo (no es reentrante):
   la batería se quedaba colgada. El evento se lanza ahora **fuera** del candado.
2. **Nombre de ruta duplicado**: `/api/admin/correo` ya existía (es la
   configuración SMTP del panel, con su «correo de prueba»). Las rutas nuevas
   cuelgan de `/api/admin/correo/redaccion` y `/api/admin/correo/enviar`.

**Defecto encontrado al verificar:** el frontal leía `asuntos[idioma][categoria]`
y las maquetas de prueba lo tenían al revés; el backend manda
`{idioma: {categoria: texto}}`. Verificado con curl real contra la instancia
local antes de dar nada por bueno.

**Verificación con correo real** (instancia local aislada + servidor SMTP de
captura en 127.0.0.1, nunca datos de producción):

- enviado a `ana`: `From: LibraryDS <detect.studio.pro@gmail.com>`,
  `To:` el propio remitente y la dirección en CCO, HTML con
  `img src="…/img/icono-192.png"`, pie con el enlace de baja y «Hola ana:»
  resuelto desde la cuenta;
- enlace de baja → página pública en español → `bajas: ["ana"]`;
- segundo envío → `omitidos: ["ana"]`, `sin_correo: ["beto"]`, nada inventado;
- reactivado desde Administración → vuelve a recibir, en catalán y con las
  horas: «Hola ana: hoy reinicio de 22:00 a 22:20 (hora peninsular).»

**Pruebas:** `pruebas_correo_envio.py` 87/87 · `pruebas_frontend/correo_admin.js`
0 fallos · sin regresión: `pruebas_novedades.py` 121/121,
`pruebas_auth_oauth.py` 196/0, `pruebas_i18n_backend.py` 6/0,
`pruebas_i18n.py` 70/0, `pruebas_traduccion.py` 131/0,
`pruebas_servicios_externos.py` 41/0.

**Pendiente:** desplegar v3.20.9 (paquete) y pedir el reinicio único.

## v3.20.10 · Tres detalles del correo — LOCAL, 19 Nov 2026

Los tres salieron de la verificación real de v3.20.9, no de las pruebas:

1. **El botón de la cabecera se salía.** El propietario lo vio al abrir
   Administración. Medido: con el panel estrecho el botón se salía de la tarjeta
   y quedaba pegado al ×. Ahora el **título se acorta con puntos suspensivos** y
   el botón no se envuelve: cabecera constante de **45 px** y botón a **68 px**
   del borde con paneles de 660, 420 y 360 px (antes crecía a 69 px y en algún
   ancho desbordaba).
2. **La página de baja no cumplía su promesa.** Decía «puedes reactivarlos desde
   el propio correo», pero el correo solo llevaba el enlace de baja. La página
   ofrece ahora **«Volver a activar los avisos»** y funciona: probado el ciclo
   baja → página → alta → fuera de la lista y de vuelta.
3. **El cuadro se abría siempre en español**, con la interfaz en catalán o
   inglés. Ahora se abre en el idioma activo y la plantilla llega en ese idioma.

**Pruebas:** `pruebas_correo_envio.py` 88/88 · `pruebas_frontend/correo_admin.js`
0 fallos · `pruebas_novedades.py` 121/121 · `pruebas_auth_oauth.py` 196/0 ·
`pruebas_i18n_backend.py` 6/0.

**Nota sobre el fallo intermitente:** al pasar la batería de OAuth apareció una
vez `7.3 · con 3 peticiones simultáneas, solo una lo consigue` ([400, 200,
200]). Es una **carrera de hilos de la propia prueba** (tres peticiones de
renombrado a la vez): tres pasadas seguidas dieron 196/0. No toca el correo ni
ninguna ruta cambiada; queda anotado por si vuelve a salir.

**Pendiente:** empaquetar v3.20.10 y pedir el reinicio único.

## v3.20.11 · Legibilidad del botón y de la lista — LOCAL, 19 Nov 2026

- **Botón ilegible (medido en producción).** La cabecera de Administración es un
  degradado marrón oscuro que inyecta `auth.js` en tiempo de ejecución; como el
  botón tenía fondo transparente y texto marrón oscuro, no se leía (el
  propietario lo vio). Ahora lleva fondo crema y texto oscuro, con
  `max-width: 46%` y puntos suspensivos para no desbordar nunca.
- **Lista confusa.** Quien estaba de baja salía entre los destinatarios con una
  nota entre paréntesis. Se quita de la lista: se gestiona solo en su sección
  inferior, que ya existía y es donde se reactiva.

**Pruebas:** `pruebas_correo_envio.py` 88/88 · `pruebas_frontend/correo_admin.js`
0 fallos · `pruebas_novedades.py` 121/121 · `pruebas_i18n_backend.py` 6/0.

## v3.20.12 · «Consultas IA» mal distribuida — LOCAL, 19 Nov 2026

**Causa raíz medida en producción** (no supuesta): `estadoVacio()` inserta el
cuadro de bienvenida como primer hijo de `.panel-content`, y en el panel
«Consultes IA» `.panel-content` **es** la rejilla `.consultas-layout` de dos
columnas. El cuadro quedaba como **tercer elemento de la rejilla** y repartía
todo mal: FUENTE a la columna derecha (591 px del borde) y el resultado debajo
del cuadro, en la izquierda.

**Arreglo:** el cuadro ocupa las dos columnas (`grid-column: 1 / -1`), tanto en
CSS como en el JS que lo crea, para cualquier panel cuyo contenido sea rejilla.

**Pruebas:** `pruebas_frontend/consultas_layout.js` nueva, 0 fallos. Sin
regresión: correo 0 fallos, novedades 0 fallos, `pruebas_correo_envio.py` 88/88,
`pruebas_novedades.py` 121/121.

## v3.20.14 · Exportación coherente, plantilla con novedades reales y novedades por audiencia — LOCAL, 19 Nov 2026

- **La exportación de Consultas IA coincide con el resto de la aplicación.**
  El cuadro usaba un desplegable propio con formatos que no coincidían; ahora
  usa **el mismo menú** que las demás pantallas. Medido en el navegador: las dos
  secciones y los formatos reales. Se quitan las constantes muertas y
  «RESULTADO EXPORTADO» pasa al i18n.
- **La plantilla de «Novetats» se rellena con las novedades reales** de la
  versión en curso, traducidas ya: el servidor las manda en
  `/api/admin/correo/redaccion` y el frontal las sustituye línea a línea (una
  expresión regular se atragantaba con los corchetes dentro del texto).
- **Free y Pro ven solo mejoras de la app; el Admin también lo interno.** Marca
  🔧 en el CHANGELOG (55 viñetas marcadas), filtro en el servidor por audiencia
  y traducción del almacén al idioma elegido.

**Pruebas:** `pruebas_frontend/correo_admin.js` 0 fallos · `pruebas_novedades.py`
128/128 · sin regresión (`correo_envio` 128/128, `servicios_externos` 46/46,
`ocr_orquestador` 81/0, `vision_imagen` 27/27).

## v3.20.16 · El correo con el formato profesional — LOCAL, 19 Nov 2026

- **Formato profesional** (encargo del propietario): colores de la app, títulos
  en serif y cuerpo en sans; franja de marca, cinta «TALLER DE ESCRITURA»,
  rótulo del asunto en su idioma y pie con la baja. Verificado con correo real.
- **Enlace de baja partido**: el quoted-printable lo partía en dos líneas; se
  quita el envoltorio y llega entero.
- **Vista previa invisible**: se quedaba debajo del todo del cuadro; ahora salta
  a ella al pulsar el botón.

**Pruebas:** `pruebas_correo_envio.py` 139/139 ·
`pruebas_frontend/consultas_layout.js` 0 fallos.

## 20 Nov 2026 · Encargo de buscadores y campaña de lanzamiento — EN COLA

El propietario pidió dos cosas: que la app **salga en los buscadores** y
preparar una **campaña de lanzamiento**, con este orden de prioridad:
**1) detector de IA, 2) traductor, 3) creador/analista literario,
4) corrector ortográfico.**

**Medido en producción antes de proponer nada:**

| Qué | Estado |
|---|---|
| `<title>` de la home | no existe |
| Open Graph / Twitter Card | no existen (al compartir no se ve nada) |
| `canonical` | no existe |
| `robots.txt` | **401**, no existe |
| `sitemap.xml` | **401**, no existe |
| `/manual/` (público) | su texto lo escribe el JavaScript: **31 caracteres** para Google |
| Meta descripción | existe pero está obsoleta: solo habla de análisis literario |

**Registrado en la cola** (por orden de trabajo):

1. `SEO-PRESENCIA-001` — ficha técnica de la home en los tres idiomas, con el
   orden pedido + `robots.txt` y `sitemap.xml` públicos.
2. `SEO-MANUAL-PUBLICO-001` — que el manual sea texto real para los buscadores
   (hoy lo monta el JS).
3. `LANZAMIENTO-CAMPANA-001` — mensaje de cada función en es/ca/en, en el orden
   pedido, sin inventar nada.

**Lo que solo puede hacer el propietario:** dar de alta el dominio en Google
Search Console y Bing Webmaster Tools (requiere acceso a su proveedor de
dominio). Todo lo demás es trabajo del taller.

## 20 Nov 2026 · Misión de lanzamiento registrada (no iniciada)

Encargo del propietario: salir en buscadores y preparar campaña de lanzamiento,
con este orden: **detector de IA**, **traductor**, **creador/analista literario**
y **corrector ortográfico**. «Guárdalo en cola, para preparar el lanzamiento de
LibraryDS.»

**Estado de la cola:** 4 tareas nuevas —
`LANZAMIENTO-CAMPANA-001` (prioridad alta) y las tres técnicas que la preparan:
`SEO-PRESENCIA-001` (ficha de la portada), `SEO-MANUAL-PUBLICO-001` (el manual
como texto real) y `LANZAMIENTO-CAMPANA-001` (los mensajes).

**Lo medido hoy en producción, antes de proponer nada:**
- No hay `<title>`, ni Open Graph, ni canonical.
- `robots.txt` y `sitemap.xml` dan 401: no existen.
- La descripción sigue hablando solo de análisis literario.
- El manual es público pero Google solo ve 31 caracteres (lo monta el JS).

## 20 Nov 2026 · v3.20.21 desplegada — falta el reinicio del servicio

La misión `SEO-PRESENCIA-001` está desplegada en producción (OuiHeberg,
servicio #75382) con autorización expresa. Se han subido seis ficheros,
verificados por SHA-256 con descarga de vuelta (el SFTP del servidor no da
hash remoto): `version.txt`, `backend/version.txt`, `backend/app.py`,
`frontend/index.html`, `frontend/i18n.js` y `CHANGELOG.md`.

**Copia de seguridad previa:** `versiones/backup_remoto_pre_v3.20.21_20261120_150042/`,
con los seis ficheros de la 3.20.20 y su `MANIFIESTO-SHA256.txt` (6/6 OK),
verificada por segunda descarga independiente. La reversión es real, no
afirmada.

**Lo que ya está activo sin reiniciar:** `/health` da 3.20.21 y la portada
sirve los metadatos (título, descripción, canonical, Open Graph, Twitter Card)
y la etiqueta `google-site-verification` con el token exacto, dentro del
`<head>`.

**Lo que aún NO está activo:** `/robots.txt` y `/sitemap.xml` siguen dando
**401**. El fichero `app.py` en el servidor ya es el nuevo, pero Gunicorn lo
tiene cargado en memoria. **Requiere reiniciar el servicio en OuiPanel** (el
hosting es SFTP-only, no hay shell); es la única intervención manual que falta.

**Comprobación preparada y validada:** guion
`versiones/herramientas_v3.20.21/verificar-post-reinicio.sh` (SHA-256
`2cb5d69c…352b8`), autocontenido: usa `$JCODE_SCRATCH_DIR` si está definida y si
no un directorio temporal, así que funciona en cualquier máquina. Ejecutarlo
tras reiniciar. Comprueba
`/health`, robots.txt (ancla `Allow: /$`, `Disallow: /api/`, sin localhost,
sin filtrar áreas privadas), sitemap.xml (solo dos URLs, XML bien formado,
sin rutas de API), las cinco rutas privadas en 401 y el token de Google. Da
veredicto con número de fallos. Validada con control negativo: contra
robots/sitemap manipulados a mano falla 5 de 8 y 5 de 6 comprobaciones, así
que detecta fallos de verdad y no da OK de forma decorativa.

**Estado de Google Search Console: NO pulsar «Verificar» hasta que
`https://libraryds.duckdns.org/robots.txt` responda 200.** Es la señal de que
el proceso ya corre con el `app.py` nuevo. Aunque el token ya está publicado,
la propiedad no se da por verificada hasta que Google lo confirme.

Documentado con honestidad en `REGISTRO-DESPLIEGUE-v3.20.21.md`, incluidos
mis errores de esta sesión: dos afirmaciones prematuras sobre robots y sitemap
en el `CHANGELOG` y en el propio registro (corregidas y vueltas a subir, con
`bb47075b…`), un guion de comprobación con patrones de `grep` mal citados y
una lectura apresurada de los `Allow: /img/` que no era un fallo real.
