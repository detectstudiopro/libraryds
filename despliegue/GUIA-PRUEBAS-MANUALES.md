# Guía de pruebas manuales — LibraryDS v2.4.0 (local)

Marca cada casilla cuando la pases. **Nada de esta guía está validado aún**:
las comprobaciones automáticas (138) pasaron, pero lo de abajo es lo que
queda **por probar a mano**, sobre todo en iPhone/Safari real.

Antes de empezar: abre `http://localhost:5002` (local) o la URL de producción
(que sigue en v2.3.0) y comprueba abajo a la derecha la versión que pone la app.

## 1. Acceso y roles
- [ ] Pantalla de acceso: aparecen «Acceso Free», usuario/contraseña y «Crear cuenta».
- [ ] **Free**: entrar y ver solo 7 paneles de navegación (sin rueda ⚙️ de Admin).
- [ ] **Pro**: igual que Free en interfaz (permisos equivalentes salvo Admin).
- [ ] **Admin**: la rueda ⚙️ aparece arriba a la derecha y abre el único panel de configuración.
- [ ] Con sesión anónima distinta en otra pestaña/móvil, las sesiones no se contaminan.
- [ ] Cerrar sesión: vuelve a la pantalla de acceso y no se hereda nada.

## 2. Navegación (incluido lo corregido en v2.4.0)
- [ ] Los 7 botones cambian de panel siempre, sin que se vean dos paneles a la vez.
- [ ] En Admin, desactivar una pestaña (p. ej. Traducciones) y Guardar: el botón desaparece.
- [ ] **Estando dentro** de la pestaña que desactivas: la vista vuelve sola a Documento.
- [ ] Recargar con F5/cmd-R: las pestañas apagadas siguen ocultas (antes reaparecían).
- [ ] Reactivar la pestaña: vuelve a tener UN solo panel activo.
- [ ] Cerrar el modal con la ✕, con Esc y con clic fuera: siempre queda cerrado.
- [ ] En móvil (390 px de ancho): todo cabe, sin scroll horizontal.

## 3. Carga y lectura de PDF
- [ ] Subir un PDF normal: se lee el texto y el contador de palabras cuadra.
- [ ] Aparece el enlace **⬇ Original** junto al nombre; al pulsarlo baja el archivo tal cual se subió.
- [ ] Subir un PDF protegido con contraseña: mensaje claro («protegido con contraseña»), no «corrupto».
- [ ] Subir un PDF escaneado (foto/imagen sin texto): mensaje que propone OCR (Stirling si está configurado).
- [ ] Subir un PDF roto (p. ej. renombrar un .txt a .pdf): mensaje «¿está corrupto o incompleto?».
- [ ] El documento original de un usuario NO es accesible desde la cuenta de otro (debe dar error/404).

## 4. Exportaciones
- [ ] Los 10 formatos exportan y se abren: txt, rtf, docx, odt, html, csv, xlsx, ods, png, pdf.
- [ ] En RTF con acentos y emoji: al abrirlo en Word se ven «café, 🎉» (no aparecen `?`).
- [ ] En DOCX/ODT el texto y los párrafos son los del documento.

## 5. Corrección, análisis y traducción
- [ ] «Preparar análisis» en Editorial/Literario/Corrección/IA: salen resultados reales.
- [ ] Traducir un texto corto: aparece la traducción y el proveedor (MyMemory).
- [ ] Traducir un texto largo: aparece el aviso de que solo se traducen los primeros 4.000 caracteres.
- [ ] Con el router apagado/simulando sin red: mensaje concreto («Sin conexión con MyMemory»), nunca una traducción inventada.

## 6. Persistencia y datos
- [ ] Escribir en el editor, recargar la página: el texto sigue.
- [ ] Cambiar de usuario en el mismo navegador: no se ve nada del usuario anterior.
- [ ] Borrar documento: limpia las pestañas pero no rompe nada; el original sigue descargable si se vuelve a cargarlo.

## 7. iPhone con Safari (PENDIENTE: no probado)
- [ ] Abrir la URL en Safari del iPhone, iniciar sesión.
- [ ] Tamaños: nada cortado, botones grandes, sin zoom automático.
- [ ] Subir un PDF desde «Ficheros» del iPhone.
- [ ] Descargar el ⬇ Original y abrirlo.
- [ ] Probar con mala conexión (modo avión a medias): mensajes claros, no pantalla en blanco.

## 8. Si algo falla
- Anota el mensaje exacto, la versión (abajo a la derecha) y la hora.
- En local, los logs: `~/Library/Logs/libraryds*.log` (o `launchctl list com.albertruiz.libraryds`).
- **Backups disponibles hoy** (en el propio proyecto, no los borres):
  `frontend/script.js.bak_faseC_20261031_1326`, `frontend/index.html.bak_faseC_20261031_1326`,
  `frontend/style.css.bak_faseC_20261031_1326`, `backend/app.py.bak_faseC_20261031_1326`,
  `backend/exportadores.py.bak_faseC_20261031_1326` → estado v2.3.0 justo antes de la fase C.
- Instantánea completa del estado v2.4.0: `versiones/snap_v240_20261031_1645/`
  (código + configuraciones, con hashes SHA-256 verificados).

## 9. Autenticación (v2.5.0) — comprobar a mano
- [ ] Acceso: aparece «¿He olvidado mi contraseña?» bajo «Entrar».
- [ ] Recuperación: escribir el correo de la cuenta → mensaje de «si ese correo
      pertenece a una cuenta…» + aviso honesto de que el envío de correo está
      inactivo (o el correo real, si el admin activó SMTP).
- [ ] Con el enlace del administrador (panel Admin → Correo → buzón): abre
      `?recuperar=CODIGO`, cambio de contraseña, y entrada con la nueva.
- [ ] Botones «Continuar con Google/Apple»: si el admin no puso credenciales,
      aparecen desactivados con el motivo (no deben fingir acceso).
- [ ] Con credenciales: entrar con Google crea/recupera la cuenta sin duplicar.
- [ ] «Mi cuenta» (cabecera): métodos de acceso, vincular Google/Apple con la
      sesión abierta, desvincular (impidiendo quedarse sin método).
- [ ] Cambiar la contraseña desde «Mi cuenta»: las demás sesiones se cierran.
- [ ] Admin: ⚙️ → «Acceso con Google/Apple» y «Correo (SMTP)» muestran estado y
      nunca los secretos.

## 9b. Corrección y Análisis IA (v2.5.5) — comprobar a mano
- [ ] Corrección: escribir un texto con faltas («save», «estava», «canpo», sin ¿)
      y pulsar **🔤 Corregir ortografía**: se remarcan los errores, al pulsar
      sobre uno se ve la sugerencia y «✅ Aplicar todo» reescribe el texto.
- [ ] Corrección: pulsar **❗ Corregir puntuación**: arregla ¿/¡, «!!»→«!»,
      espacio antes de coma y puntos suspensivos.
- [ ] Análisis IA: desde la pestaña Documento, «Preparar análisis» debe dejar
      la pestaña IA con resultado (ya no pide pulsar su propio botón).
- [ ] Análisis IA: con resultado visible, «⬇️ Exportar datos» ofrece los 10
      formatos (CSV/XLSX/ODS de datos; PDF/DOCX/TXT… de informe).
- [ ] Análisis IA: no debe aparecer el mensaje «Todavía no se ha ejecutado
      ningún análisis…» (queda solo el aviso de que es orientativa).
- [ ] iPhone/Safari: repetir lo anterior (PENDIENTE de prueba física).

## 9c. Bloques A–D (v2.5.13–v2.5.16) — protocolo para iPhone/Safari

Pruebas que SOLO puede hacer el usuario con dispositivo real. No han sido
ejecutadas por el asistente (no hay iPhone disponible en este entorno).

### Administración y roles (Bloque A)
- [ ] Entrar con la cuenta **admin**: aparece la rueda ⚙️ arriba a la derecha.
- [ ] Pulsar la rueda: se abre «⚙️ Configuración LibraryDS» con sus 8 secciones.
- [ ] Entrar con una cuenta **Pro** y con una **Free**: la rueda NO aparece.
- [ ] Con una sesión Free abierta, la cabecera dice «Acceso Free · Invitado» y
      aparece el botón «Identificarme», que lleva a la pantalla de acceso.
- [ ] Cerrar sesión y volver a entrar como admin: la rueda aparece sin recargar.

### Prueba gratuita (Bloque B)
- [ ] Acceso Free: la cabecera debe mostrar el banner «Prueba gratuita: te
      quedan N días».
- [ ] Con el correo configurado: pedir código, recibirlo, verificar y entrar.
- [ ] «Enviar otro código» funciona y el código anterior deja de valer.

### Idioma del documento y lectura (Bloque C)
- [ ] Cargar un documento en catalán y pulsar 🗣️ **Idioma**: debe decir
      «Idioma dominante: Català».
- [ ] Pulsar 🔊 **Leer**: la voz debe ser catalana (ca-ES). Si el iPhone no
      tiene descargada la voz catalana, aparece el aviso explicativo y la
      indicación de descargarla en Ajustes › Accesibilidad › Voces.
- [ ] Documento en español con una cita en inglés: la cita se lee en inglés y
      el resto en español.

### Internacionalización (Bloque D)
- [ ] Administración → «Idioma de interfaz»: cambiar a **Català** y a
      **English**; toda la interfaz cambia SIN recargar.
- [ ] Cerrar la pestaña del navegador, volver a abrir la app: el idioma
      elegido se mantiene.
- [ ] La pantalla de acceso también aparece en el idioma elegido.
- [ ] Ningún texto debe quedar en español cuando la interfaz está en catalán o
      inglés (revisar especialmente los diálogos).

### Pantallas pequeñas
- [ ] A 390 px de ancho: nav, ribbon, paneles y modales sin desbordes; la rueda
      ⚙️ visible y pulsable; el selector de idioma usable.

## 9d. Selector de idioma y lectura multilingüe (v2.5.18) — iPhone/Safari
- [ ] El selector con banderas aparece en la cabecera de la pantalla principal
      SIN abrir la rueda dentada, con la sesión de Invitado, Free, Pro y Admin.
- [ ] También aparece en la pantalla de acceso (antes de iniciar sesión).
- [ ] Seleccionar «Català» o «English» cambia TODA la interfaz al instante, sin
      recargar: navegación, Ribbon, paneles, diálogos y mensajes.
- [ ] Cerrar la pestaña y volver a abrir: el idioma elegido se mantiene.
- [ ] Cerrar sesión y entrar de nuevo: el idioma se mantiene.
- [ ] Documento en catalán con la interfaz en inglés: se lee con voz catalana
      (ca-ES). Si el iPhone no tiene descargada la voz catalana, aparece el aviso
      y esos fragmentos se omiten (no se leen con acento español).
- [ ] Documento en español → voz española; documento en inglés → voz inglesa.
- [ ] A 390 px: el selector no desplaza el Ribbon ni produce desbordes.

## 9e. Iconos del selector de idiomas (v2.5.19) — iPhone/Safari
- [ ] Las tres banderas se ven correctamente (bandera de España, senyalera y
      Union Jack), sin cuadrados de color ni caracteres raros.
- [ ] El icono del disparador cambia al elegir otro idioma.
- [ ] Se ve bien sobre la cabecera oscura y sobre la pantalla de acceso clara.
- [ ] No se deforma ni se recorta (círculo de 22 px).
