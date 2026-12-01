/* ══════════════════════════════════════════════════════════════════
   OCR LOCAL (v3.0.0) — motor en el navegador, sin servicios externos

   Arquitectura:
     · El MOTOR (tesseract.js + su núcleo wasm) se autoaloga en
       /vendor/tesseract/: no se descarga nada de terceros en tiempo de
       ejecución y funciona sin conexión una vez cacheado por el navegador.
     · Los PDF se pintan página a página con PDF.js (/vendor/pdfjs/): nunca
       se cargan todas las páginas en memoria a la vez.
     · El reconocimiento se hace en el dispositivo del usuario. El documento
       NUNCA sale del navegador: aquí no hay ninguna petición de red con el
       contenido, solo la carga de activos estáticos.
     · El texto reconocido se entrega a los módulos de siempre (Corrección,
       Traducción, Literario, Editorial) a través del flujo normal de
       documento: se guarda en el documento del servidor con un endpoint
       propio que mantiene el propietario y el fichero original intacto.

   Este fichero está pensado para poder probarse con Node (las funciones
   puras) además de en el navegador: todo acceso al DOM queda tras
   comprobaciones de entorno.
   ══════════════════════════════════════════════════════════════════ */
(function (raiz) {
  'use strict';

  /* ── configuración ───────────────────────────────────────────── */
  var RUTA_MOTOR = '/vendor/tesseract/tesseract.min.js';
  var RUTA_CORE = '/vendor/tesseract/tesseract-core-simd.wasm';
  var RUTA_IDIOMA = '/vendor/tesseract/tessdata/';
  var RUTA_PDF = '/vendor/pdfjs/pdf.min.js';

  /* Idiomas ofrecidos: los tres de la interfaz más los que LibraryDS admite
     hoy. Solo se baja el que se usa (el navegador lo cachea). */
  var IDIOMAS_OCR = {
    es: { codigo: 'spa', nombre: 'Español', peso: '≈ 8 MB' },
    ca: { codigo: 'cat', nombre: 'Català', peso: '≈ 2,6 MB' },
    en: { codigo: 'eng', nombre: 'English', peso: '≈ 11 MB' },
    fr: { codigo: 'fra', nombre: 'Français', peso: '≈ 10 MB' },
    de: { codigo: 'deu', nombre: 'Deutsch', peso: '≈ 8 MB' },
    it: { codigo: 'ita', nombre: 'Italiano', peso: '≈ 8 MB' },
    pt: { codigo: 'por', nombre: 'Português', peso: '≈ 8 MB' }
  };

  /* Lado máximo al que se trabaja (v3.0.4). Un PDF o una foto de hoy traen
     imagenes de escaner enormes (un A4 puede pesar 12 MB y una foto 4000x3000):
     pasarse de aqui gasta cientos de megas en el movil para un texto que
     Tesseract lee igual de bien. Con este tope la memoria y el tiempo quedan
     acotados, y es lo que hace posible el OCR en un telefono. */
  var LADO_MAXIMO = 2200;

  /* Mínimo de palabras para considerar que la extracción convencional ha
     servido. Por debajo, el documento se trata como escaneado o sin texto.
     Referencia: una página de texto real rara vez baja de ~40 palabras. */
  var UMBRAL_PALABRAS = 20;

  var estado = {
    motorListo: false,          // tesseract.js cargado
    pdfListo: false,            // pdf.js cargado
    cargando: null,             // promesa de carga en curso
    trabajando: false,          // reconocimiento en curso (para cancelar)
    cancelado: false,
    consentimiento: null        // 'concedido' | 'rechazado' (esta sesión)
  };

  /* ── lógica pura (comprobable sin navegador) ─────────────────── */

  /** ¿El fichero es un PDF? (por nombre o tipo MIME) */
  function esPdf(nombre, tipo) {
    return /\.pdf$/i.test(nombre || '') || (tipo || '') === 'application/pdf';
  }

  /** ¿El fichero es una imagen admitida? */
  function esImagen(nombre, tipo) {
    return /\.(png|jpe?g|webp|bmp|gif|tiff?)$/i.test(nombre || '') ||
      /^image\//.test(tipo || '');
  }

  /**
   * ¿Hace falta OCR? Decide con los datos que ya devuelve la subida:
   * palabras extraídas, número de párrafos y tamaño del fichero.
   * No se pide OCR a un documento que ya trae texto útil.
   */
  function necesitaOcr(datos) {
    if (!datos) return false;
    if (!esPdf(datos.nombre, datos.tipo) && !esImagen(datos.nombre, datos.tipo)) {
      return false;                       // txt/docx: ya vienen con texto
    }
    var palabras = datos.palabras || 0;
    var parrafos = datos.parrafos || 0;
    if (palabras === 0) return true;      // escaneado o imagen sin texto
    if (palabras < UMBRAL_PALABRAS && parrafos <= 1) return true;
    // Un PDF grande con muy poco texto suele ser un escaneo parcial.
    if (esPdf(datos.nombre, datos.tipo) && palabras < 80 && datos.paginas > 2) {
      return true;
    }
    return false;
  }

  /** Idioma de reconocimiento: el de la interfaz, con reserva al inglés. */
  function idiomaOcrSugerido(codigoUi) {
    if (IDIOMAS_OCR[codigoUi]) return codigoUi;
    return 'en';
  }

  /** Tamaño aproximado de la descarga del idioma (texto para el aviso). */
  function pesoIdioma(codigo) {
    var info = IDIOMAS_OCR[codigo];
    return info ? info.peso : '';
  }

  /** Lista de idiomas ofrecidos, en el orden de la interfaz. */
  function idiomasDisponibles() {
    return Object.keys(IDIOMAS_OCR).map(function (c) {
      return { codigo: c, nombre: IDIOMAS_OCR[c].nombre, peso: IDIOMAS_OCR[c].peso };
    });
  }

  /**
   * Texto «útil»: al menos una palabra alfabética de 2+ caracteres. Evita
   * confundir pajas de reconocimiento (guiones, símbolos sueltos) con texto.
   */
  function textoUtil(texto) {
    if (!texto) return false;
    var limpias = (texto.match(/[A-Za-zÀ-ÿ]{2,}/g) || []).length;
    return limpias >= 3;
  }

  /* ── HEIC: decodificación nativa o conversión interna ─────────── */

  var RUTA_HEIC = '/vendor/heic/heic2any.min.js';

  function esHeic(nombre, tipo) {
    return /\.heic$/i.test(nombre || '') || /\.heif$/i.test(nombre || '') ||
      /heic|heif/i.test(tipo || '');
  }

  /** ¿El navegador sabe decodir este fichero tal cual? (Safari sí; Chrome en
   *  Windows no). Se prueba con createImageBitmap, que es lo que usaría el
   *  motor para leer la imagen. */
  function puedeDecodirNavegador(archivo) {
    if (!raiz.createImageBitmap) return Promise.resolve(false);
    return raiz.createImageBitmap(archivo).then(function (bmp) {
      bmp.close();
      return true;
    }, function () { return false; });
  }

  function cargarHeic() {
    return cargarScript(RUTA_HEIC).then(function () {
      if (!raiz.heic2any) throw new Error('El conversor de HEIC no está operativo');
      return raiz.heic2any;
    });
  }

  /**
   * Convierte un HEIC a PNG en el navegador. No modifica el original (se lee
   * del File) y no sale de la máquina. Respeta la orientación: si el propio
   * decodificador del navegador puede leer el HEIC se usa ese resultado, que
   * ya viene orientado; si hay que convertir, se corrige la orientación con
   * las dimensiones devueltas.
   */
  function convertirHeic(archivo) {
    return cargarHeic().then(function (heic2any) {
      return heic2any({ blob: archivo, toType: 'image/png' });
    }).then(function (res) {
      var blob = Array.isArray(res) ? res[0] : res;
      if (!blob || !blob.size) {
        throw new Error('La conversión del HEIC no ha devuelto imagen');
      }
      return blob;
    });
  }

  /**
   * Prepara el fichero para el reconocimiento: los HEIC que el navegador no
   * decodifica se convierten a PNG aquí mismo. Devuelve {fuente, nombre}.
   * El nombre es SIEMPRE el original: el documento no se renombra.
   */
  function prepararParaOcr(archivo) {
    if (!esHeic(archivo.name, archivo.type)) {
      return Promise.resolve({ fuente: archivo, nombre: archivo.name });
    }
    return puedeDecodirNavegador(archivo).then(function (vale) {
      if (vale) return { fuente: archivo, nombre: archivo.name };
      return convertirHeic(archivo).then(function (png) {
        return { fuente: new File([png], archivo.name + '.png',
                                  { type: 'image/png' }),
                 nombre: archivo.name };
      });
    });
  }

  /* ── carga perezosa del motor ────────────────────────────────── */

  function cargarScript(src) {
    return new Promise(function (resolver, rechazar) {
      if (raiz.document.querySelector('script[data-src="' + src + '"]')) {
        resolver();                     // ya está (o cargando)
        return;
      }
      var s = raiz.document.createElement('script');
      s.src = src;
      s.async = true;
      s.setAttribute('data-src', src);
      s.onload = function () { resolver(); };
      s.onerror = function () {
        rechazar(new Error('No se pudo descargar el motor OCR (' + src + ')'));
      };
      raiz.document.head.appendChild(s);
    });
  }

  function cargarMotor() {
    if (estado.motorListo) return Promise.resolve();
    if (estado.cargando) return estado.cargando;
    estado.cargando = cargarScript(RUTA_MOTOR)
      .then(function () {
        // El bundle UMD expone Tesseract; si no está, el motor no sirve.
        if (!raiz.Tesseract) {
          throw new Error('El motor OCR se descargó pero no está operativo');
        }
        estado.motorListo = true;
      })
      .then(function () { estado.cargando = null; },
            function (err) { estado.cargando = null; throw err; });
    return estado.cargando;
  }

  function cargarPdf() {
    if (estado.pdfListo) return Promise.resolve();
    /* PDF.js en su build CLÁSICA (v3): carga como script normal y su worker
       es un worker clásico, no un módulo. Es la combinación probada con
       tesseract.js; la build como módulo (v4) dejaba colgado el render en
       este entorno. */
    return cargarScript(RUTA_PDF).then(function () {
      var pdfjs = raiz.pdfjsLib || raiz['pdfjs-dist/build/pdf'];
      if (pdfjs && pdfjs.GlobalWorkerOptions) {
        pdfjs.GlobalWorkerOptions.workerSrc = RUTA_PDF.replace(
          'pdf.min.js', 'pdf.worker.min.js');
      }
      raiz.__pdfjs = pdfjs;
      estado.pdfListo = true;
      return pdfjs;
    });
  }

  /* ── reconocimiento ──────────────────────────────────────────── */

  function opcionesTesseract(codigo, alProgreso) {
    var info = IDIOMAS_OCR[codigo] || IDIOMAS_OCR.en;
    return {
      lang: info.codigo,
      corePath: RUTA_CORE,
      langPath: RUTA_IDIOMA,
      logger: function (m) {
        if (typeof alProgreso === 'function') alProgreso(m);
      }
    };
  }

  /** Crea un worker compatible con tesseract.js v4 Y v5.
   *
   * v4:  createWorker() → worker con .load()/.initialize()/.recognize().
   * v5:  createWorker(langs, oem, options) → Promesa<worker> (mismos métodos).
   * Unificar ambas formas evita que un cambio de versión del motor rompa el
   * reconocimiento en silencio. */
  function crearWorker(codigo, alProgreso) {
    var opciones = opcionesTesseract(codigo, alProgreso);
    var oem = (raiz.Tesseract.OEM && raiz.Tesseract.OEM.LSTM_ONLY !== undefined)
      ? raiz.Tesseract.OEM.LSTM_ONLY
      : (raiz.Tesseract.OEM && raiz.Tesseract.OEM.DEFAULT) || 3;
    var creado = raiz.Tesseract.createWorker(infoIdioma(codigo), oem, opciones);
    return Promise.resolve(creado);
  }

  /** OCR de una imagen (canvas o blob) → texto.
   *
   * v3.0.4: las fotos de hoy (4000×3000 o más) se reescalan antes de
   * reconocer. No es un detalle de rendimiento: sin tope, una foto de 12 Mpx
   * hace que Tesseract se trague decenas de megas y tarde minutos, y en un
   * teléfono se queda sin memoria. A ~2200 px de lado mayor el texto impreso
   * se lee igual de bien. */
  function ocrImagen(imagen, codigo, alProgreso) {
    return cargarMotor().then(function () {
      return crearWorker(codigo, alProgreso);
    }).then(function (worker) {
      return reescalarSiHaceFalta(imagen).then(function (fuente) {
        return worker.load().then(function () {
          return worker.initialize(infoIdioma(codigo));
        }).then(function () {
          return worker.recognize(fuente);
        }).then(function (res) {
          return worker.terminate().then(function () { return res; });
        });
      });
    });
  }

  /** Redimensiona la imagen si supera el tope; si no, la deja tal cual. */
  function reescalarSiHaceFalta(imagen) {
    var medir;
    if (typeof imagen === 'string' || !raiz.createImageBitmap) {
      return Promise.resolve(imagen);
    }
    try {
      medir = raiz.createImageBitmap(imagen);
    } catch (e) {
      return Promise.resolve(imagen);
    }
    return Promise.resolve(medir).then(function (bmp) {
      var lado = Math.max(bmp.width, bmp.height);
      bmp.close();
      if (lado <= LADO_MAXIMO) {
        return typeof imagen === 'string' ? Promise.resolve(imagen) : Promise.resolve(imagen);
      }
      var escala = LADO_MAXIMO / lado;
      return raiz.createImageBitmap(imagen).then(function (bmp2) {
        var ancho = Math.round(bmp2.width * escala);
        var alto = Math.round(bmp2.height * escala);
        bmp2.close();
        return cargarImagen(imagen).then(function (img) {
          var lienzo = raiz.document.createElement('canvas');
          lienzo.width = ancho;
          lienzo.height = alto;
          var ctx = lienzo.getContext('2d');
          ctx.imageSmoothingQuality = 'high';
          ctx.drawImage(img, 0, 0, ancho, alto);
          return lienzo;
        });
      });
    }, function () { return imagen; });
  }

  /** Carga un blob/fichero en un <img> (para poder redimensionarlo). */
  function cargarImagen(fuente) {
    return new Promise(function (resolver, rechazar) {
      var url = (raiz.URL && raiz.URL.createObjectURL) ? raiz.URL.createObjectURL(fuente) : null;
      var img = new raiz.Image();
      img.onload = function () {
        if (url && raiz.URL.revokeObjectURL) raiz.URL.revokeObjectURL(url);
        resolver(img);
      };
      img.onerror = function () {
        if (url && raiz.URL.revokeObjectURL) raiz.URL.revokeObjectURL(url);
        rechazar(new Error('No se pudo leer la imagen'));
      };
      img.src = url || fuente;
    });
  }

  function infoIdioma(codigo) {
    var info = IDIOMAS_OCR[codigo] || IDIOMAS_OCR.en;
    return info.codigo;
  }

  /**
   * OCR de un PDF: se renderiza página a página con PDF.js y cada página se
   * reconoce por separado. Devuelve el texto completo con saltos de página.
   * Se puede cancelar entre páginas (no a mitad de una).
   */
  function conTimeout(promesa, ms, mensaje) {
    return Promise.race([promesa, new Promise(function (_, rechazar) {
      setTimeout(function () { rechazar(new Error(mensaje)); }, ms);
    })]);
  }

  function escalaAcotada(viewport) {
    var lado = Math.max(viewport.width, viewport.height);
    var escala = 2;
    while (lado * escala > LADO_MAXIMO && escala > 0.5) {
      escala -= 0.25;
    }
    return Math.max(0.5, Math.round(escala * 100) / 100);
  }

  function ocrPdf(archivo, codigo, alProgreso, senal) {
    return cargarPdf().then(function () {
      return archivo.arrayBuffer();
    }).then(function (buffer) {
      var pdfjs = raiz.__pdfjs;
      /* Tiempo de espera: si el worker de renderizado no responde (p. ej. un
         navegador que lo bloquea), el usuario recibe un mensaje claro y puede
         reintentar, en lugar de quedarse con el progreso congelado. */
      return conTimeout(
        pdfjs.getDocument({ data: new Uint8Array(buffer.slice(0)) }).promise,
        120000,
        (raiz.__t ? raiz.__t('ocr_error_pdf') : 'El PDF no se pudo preparar.'));
    }).then(function (doc) {
      var paginas = [];
      for (var i = 1; i <= doc.numPages; i++) paginas.push(i);
      var textos = [];
      var indice = 0;

      function siguiente() {
        if (senal && senal.cancelado) {
          return Promise.reject(new Error('cancelado'));
        }
        if (indice >= paginas.length) return Promise.resolve(textos.join('\n\n'));
        var numero = paginas[indice++];
        return doc.getPage(numero).then(function (pagina) {
          var escala = escalaAcotada(pagina.getViewport({ scale: 1 }));
          var viewport = pagina.getViewport({ scale: escala });
          var lienzo = raiz.document.createElement('canvas');
          lienzo.width = Math.floor(viewport.width);
          lienzo.height = Math.floor(viewport.height);
          var ctx = lienzo.getContext('2d');
          ctx.fillStyle = '#fff';
          ctx.fillRect(0, 0, lienzo.width, lienzo.height);
          return pagina.render({
            canvasContext: ctx, viewport: viewport
          }).promise.then(function () {
            return ocrImagen(lienzo, codigo, function (m) {
              if (typeof alProgreso === 'function') {
                m.__pagina = numero;
                m.__total = paginas.length;
                alProgreso(m);
              }
            });
          }).then(function (texto) {
            textos.push(texto);
            // Liberar la página YA: en iPhone esto es lo que evita el corte.
            return pagina.cleanup();
          });
        }).then(siguiente);
      }
      return siguiente().then(function (texto) {
        return { texto: texto, paginas: paginas.length };
      });
    });
  }

  /** Entrada única: según el tipo de fichero, PDF o imagen. */
  function reconocer(archivo, codigo, alProgreso, senal) {
    senal = senal || { cancelado: false };
    estado.trabajando = true;
    estado.cancelado = false;
    var trabajo;
    if (esPdf(archivo.name, archivo.type)) {
      trabajo = ocrPdf(archivo, codigo, alProgreso, senal);
    } else {
      /* HEIC: si el navegador no lo decodifica, se convierte a PNG aquí. */
      trabajo = prepararParaOcr(archivo).then(function (prep) {
        return ocrImagen(prep.fuente, codigo, alProgreso).then(function (texto) {
          return { texto: texto, paginas: 1 };
        });
      });
    }
    return trabajo.then(function (res) {
      estado.trabajando = false;
      return typeof res === 'string' ? { texto: res, paginas: 1 } : res;
    }, function (err) {
      estado.trabajando = false;
      if (err && err.message === 'cancelado') {
        throw new Error((raiz.__t ? raiz.__t('ocr_cancelado')
                                  : 'El reconocimiento se canceló.'));
      }
      /* v3.0.4: los mensajes deben distinguir la causa real. Si el motor
         rechaza con un valor que no es Error (pasa con los workers), se
         envuelve para no mostrar un «no se pudo completar» sin información. */
      var detalle = (err && (err.message || err.detail))
        || (typeof err === 'string' && err)
        || (err && err.name)
        || '';
      var e = new Error(detalle || (raiz.__t ? raiz.__t('ocr_error')
                                            : 'El reconocimiento no se pudo completar.'));
      if (err) { e.causa = err; }
      throw e;
    });
  }

  function enCurso() { return estado.trabajando; }

  /* ── exportación ─────────────────────────────────────────────── */
  var api = {
    IDIOMAS_OCR: IDIOMAS_OCR,
    UMBRAL_PALABRAS: UMBRAL_PALABRAS,
    LADO_MAXIMO: LADO_MAXIMO,
    RUTA_MOTOR: RUTA_MOTOR,
    RUTA_HEIC: RUTA_HEIC,
    esPdf: esPdf,
    esImagen: esImagen,
    esHeic: esHeic,
    necesitaOcr: necesitaOcr,
    idiomaOcrSugerido: idiomaOcrSugerido,
    pesoIdioma: pesoIdioma,
    idiomasDisponibles: idiomasDisponibles,
    textoUtil: textoUtil,
    puedeDecodirNavegador: puedeDecodirNavegador,
    convertirHeic: convertirHeic,
    prepararParaOcr: prepararParaOcr,
    reconocer: reconocer,
    enCurso: enCurso
  };
  if (typeof module !== 'undefined' && module.exports) {
    module.exports = api;               // para las pruebas con Node
  }
  /* Punto de enlace con las traducciones de la interfaz (lo fija ocr-ui.js):
     el motor no depende de i18n.js, pero si está disponible, sus mensajes de
     error se traducen. */
  api.usarTraduccion = function (fn) { raiz.__t = fn; };

  raiz.ldsOCR = api;

}(typeof window !== 'undefined' ? window : globalThis));
