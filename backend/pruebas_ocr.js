#!/usr/bin/env node
/* Pruebas del motor OCR local (v3.0.0) — lógica pura, sin navegador.

   Comprueba la parte que decide CUÁNDO hace falta OCR y qué se acepta como
   texto útil, que es donde un error haría reconocer documentos que ya traen
   texto (lentitud innecesaria) o perder un escaneado (documento vacío).

   Uso:  node backend/pruebas_ocr.js
*/
'use strict';

const ocr = require('../frontend/ocr.js');

let ok = 0, fallos = 0;
function comprobar(nombre, condicion) {
  if (condicion) { ok++; console.log('  ✓ ' + nombre); }
  else { fallos++; console.log('  ✗ ' + nombre); }
}

const PDF = { nombre: 'escaneado.pdf', tipo: 'application/pdf' };
const PNG = { nombre: 'foto.png', tipo: 'image/png' };
const TXT = { nombre: 'notas.txt', tipo: 'text/plain' };
const DOCX = { nombre: 'tesis.docx', tipo: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document' };

console.log('\n1. reconocimiento de tipos');
comprobar('un .pdf es PDF', ocr.esPdf('a.pdf', '') === true);
comprobar('PDF por tipo MIME', ocr.esPdf('sin-extension', 'application/pdf') === true);
comprobar('un .png es imagen', ocr.esImagen('foto.png', '') === true);
comprobar('imagen por tipo MIME', ocr.esImagen('x', 'image/jpeg') === true);
comprobar('un .txt no es ni PDF ni imagen', ocr.esPdf('a.txt', '') === false && ocr.esImagen('a.txt', '') === false);
comprobar('un .docx no es ni PDF ni imagen', ocr.esPdf('a.docx', '') === false && ocr.esImagen('a.docx', '') === false);

console.log('\n2. decisión de cuándo hace falta OCR');
comprobar('PDF sin ninguna palabra → OCR',
  ocr.necesitaOcr({ nombre: 'e.pdf', tipo: 'application/pdf', palabras: 0, parrafos: 0, paginas: 3 }) === true);
comprobar('imagen sin palabras → OCR',
  ocr.necesitaOcr({ nombre: 'f.png', tipo: 'image/png', palabras: 0, parrafos: 0 }) === true);
comprobar('PDF largo con 15 palabras y 1 párrafo → OCR (escaneado parcial)',
  ocr.necesitaOcr({ nombre: 'e.pdf', tipo: 'application/pdf', palabras: 15, parrafos: 1, paginas: 12 }) === true);
comprobar('PDF grande (>2 págs) con muy poco texto → OCR',
  ocr.necesitaOcr({ nombre: 'e.pdf', tipo: 'application/pdf', palabras: 60, parrafos: 4, paginas: 8 }) === true);
comprobar('PDF con texto normal → SIN OCR',
  ocr.necesitaOcr({ nombre: 'b.pdf', tipo: 'application/pdf', palabras: 3500, parrafos: 40, paginas: 12 }) === false);
comprobar('DOCX con texto → SIN OCR',
  ocr.necesitaOcr({ nombre: 't.docx', tipo: DOCX.tipo, palabras: 800, parrafos: 20 }) === false);
comprobar('TXT vacío → SIN OCR (no es documento escaneado)',
  ocr.necesitaOcr({ nombre: 'v.txt', tipo: 'text/plain', palabras: 0, parrafos: 0 }) === false);
comprobar('sin datos → SIN OCR', ocr.necesitaOcr(null) === false);
comprobar('PDF corto (1 página) con 40 palabras → SIN OCR',
  ocr.necesitaOcr({ nombre: 'c.pdf', tipo: 'application/pdf', palabras: 40, parrafos: 3, paginas: 1 }) === false);

console.log('\n3. texto reconocido útil');
comprobar('una frase normal es útil', ocr.textoUtil('Capítulo primero de la novela') === true);
comprobar('solo símbolos NO es útil', ocr.textoUtil('— — · · · ... ll ...') === false);
comprobar('cadena vacía no es útil', ocr.textoUtil('') === false);
comprobar('dos letras sueltas no son útiles', ocr.textoUtil('a b') === false);

console.log('\n4. idiomas ofrecidos');
comprobar('el idioma de la interfaz se respeta (es→spa)',
  ocr.idiomaOcrSugerido('es') === 'es');
comprobar('catalán disponible', ocr.idiomasDisponibles().some(i => i.codigo === 'ca') === true);
comprobar('inglés disponible', ocr.idiomasDisponibles().some(i => i.codigo === 'en') === true);
comprobar('idioma desconocido → reserva inglés', ocr.idiomaOcrSugerido('zz') === 'en');
comprobar('cada idioma informa de su peso aproximado',
  ocr.idiomasDisponibles().every(i => typeof i.peso === 'string' && i.peso.length > 3));
comprobar('no se ofrecen más de 7 idiomas (no se descarga todo)',
  ocr.idiomasDisponibles().length <= 7);
comprobar('el peso del catalán se informa', ocr.pesoIdioma('ca').indexOf('MB') > 0);

console.log('\n5. ficheros vendidos presentes (comprobación de rutas)');
const fs = require('fs');
const path = require('path');
const raiz = path.join(__dirname, '..', 'frontend', 'vendor');
[['tesseract/tesseract.min.js', 10000],
 ['tesseract/worker.min.js', 10000],
 ['tesseract/tesseract-core-simd.wasm', 100000],
 ['tesseract/tessdata/spa.traineddata.gz', 1000000],
 ['tesseract/tessdata/cat.traineddata.gz', 1000000],
 ['tesseract/tessdata/eng.traineddata.gz', 1000000],
 ['pdfjs/pdf.min.js', 10000],
 ['pdfjs/pdf.worker.min.js', 10000]
].forEach(function (par) {
  try {
    const st = fs.statSync(path.join(raiz, par[0]));
    comprobar(par[0] + ' · ' + Math.round(st.size / 1024) + ' KB',
      st.isFile() && st.size >= par[1]);
  } catch (e) {
    comprobar(par[0] + ' ausente', false);
  }
});

console.log('\n' + (fallos === 0
  ? `TODO OK (${ok} comprobaciones, 0 fallos)`
  : `FALLOS (${ok} correctas, ${fallos} fallidas)`));
process.exit(fallos === 0 ? 0 : 1);
