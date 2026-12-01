/* Distribución del panel «Consultes IA» (v3.20.12 / v3.20.13).
   Comprueba las reglas que mantienen las dos columnas en su sitio y que el
   cuadro de resultado no recorta la imagen:
     · el cuadro de «estado vacío» ocupa las DOS columnas (medido: si no, se
       colaba como tercer elemento de la rejilla y FUENTE caía a la derecha con
       el resultado debajo del cuadro: «la página está mal distribuida»);
     · el cuadro RESULTADO se ajusta a la imagen en lugar de recortarla
       (medido: 394 px de caja con 629 px de imagen → recortada);
     · la rejilla sigue siendo de dos columnas y colapsa a una en 1024 px;
     · el HTML conserva el orden: FUENTE a la izquierda, estado/resultado a la
       derecha.
   Comprobaciones estáticas sobre los ficheros reales (jsdom no maqueta). */
const fs = require('fs');
const REPO = process.env.LDS_REPO || '.';
let fallos = 0;
const check = (n, c, d) => { console.log('  ' + (c ? '✔' : '✗') + ' ' + n + (c ? '' : ' — ' + (d || ''))); if (!c) fallos++; };

const css = fs.readFileSync(REPO + '/frontend/style.css', 'utf8');
const js = fs.readFileSync(REPO + '/frontend/script.js', 'utf8');
const html = fs.readFileSync(REPO + '/frontend/index.html', 'utf8');

console.log('\n── 1. El cuadro de estado vacío no rompe la rejilla ──');
check('el CSS lo hace ocupar las dos columnas',
      /\.consultas-layout\s*>\s*\.estado-vacio\s*\{\s*grid-column:\s*1\s*\/\s*-1/.test(css),
      'falta la regla');
check('y el JS pone lo mismo si el contenido es rejilla',
      /gridColumn\s*=\s*['"]1 \/ -1['"]/.test(js)
      && /getComputedStyle\(contenedor\)\.display\s*===\s*['"]grid['"]/.test(js),
      'falta la guarda en estadoVacio()');

console.log('\n── 2. La rejilla sigue siendo de dos columnas ──');
check('dos columnas con mínimo legible',
      /\.consultas-layout\s*\{\s*display:\s*grid/.test(css)
      && /grid-template-columns:\s*minmax\(280px,\s*1\.1fr\)\s*minmax\(300px,\s*1\.4fr\)/.test(css),
      'columnas cambiadas');
check('en pantalla estrecha colapsa a una columna (medido: 1024 px)',
      /@media[^{]*max-width:\s*\d+px[^{]*\{[\s\S]{0,1200}?\.consultas-layout\s*\{[^}]*grid-template-columns:\s*1fr/.test(css),
      'sin colapso en móvil');
check('los hijos de la rejilla no se desbordan',
      /\.consultas-layout\s*>\s*\*[\s\S]{0,200}?min-width:\s*0/.test(css),
      'falta min-width: 0');

console.log('\n── 3. El HTML mantiene el orden correcto ──');
const izq = html.indexOf('consultas-col-izq');
const der = html.indexOf('consultas-col-der');
const fuente = html.indexOf('fuente-caja');
const resultado = html.indexOf('id="resultado_derecha"');
check('FUENTE va en la columna izquierda',
      izq > 0 && fuente > izq && fuente < der, `izq=${izq} fuente=${fuente} der=${der}`);
check('el resultado va en la columna derecha',
      der > 0 && resultado > der, `der=${der} resultado=${resultado}`);
check('el cargador de imagen está en la columna izquierda, antes del botón',
      html.indexOf('zona_imagen') > izq && html.indexOf('zona_imagen') < der);

console.log('\n── 4. El cuadro RESULTADO no recorta la imagen ──');
// Comprobado con búsqueda de texto literal: evita los escapes de las
// expresiones regulares, que ya dieron un susto con la barra de `<img`.
const marca = "classList.toggle('con-imagen'";
check('cuando el resultado lleva imagen, la caja se marca',
      js.indexOf(marca) >= 0 && js.indexOf('test(html)') >= 0,
      'no se marca la caja en mostrarEnResultado()');
check('y la caja marcada no tiene alto máximo ni scroll interno',
      css.indexOf('.resultado-caja.con-imagen') >= 0
      && /max-height:\s*none/.test(css.slice(css.indexOf('.resultado-caja.con-imagen'),
                                            css.indexOf('.resultado-caja.con-imagen') + 120))
      && /overflow:\s*visible/.test(css.slice(css.indexOf('.resultado-caja.con-imagen'),
                                              css.indexOf('.resultado-caja.con-imagen') + 120)),
      'falta la regla');
const reglaImg = css.slice(css.indexOf('.resultado-caja img'),
                           css.indexOf('.resultado-caja img') + 160);
check('la imagen se limita al alto de la ventana, no al del cuadro',
      /max-height:\s*74vh/.test(reglaImg), 'sin tope de ventana');
check('y nunca se sale de su columna',
      /max-width:\s*100%/.test(reglaImg), 'sin max-width');


console.log('\n── 5. Pantalla grande: el contenido no se estira sin límite ──');
const main = css.slice(css.indexOf('.app-main {'), css.indexOf('.app-main {') + 260);
check('el contenido va centrado con ancho máximo (defecto del propietario)',
      /max-width:\s*\d+px/.test(main) && /margin-inline:\s*auto/.test(main),
      'falta el ancho máximo o el centrado');
check('y no pierde el padding de los laterales',
      /padding:\s*var\(--esp-4\)\s*var\(--esp-5\)/.test(main), 'sin padding');


console.log('\n── 6. La vista previa del correo es un panel flotante ──');
check('la previa se abre en un panel flotante propio (ya no bajo del todo)',
      /correo-modal-previa/.test(js) && /correo-previa-marco/.test(js),
      'sigue dependiendo del cuadro enterrado');
check('y se cierra con su botón, con Escape y con un clic fuera',
      /correoPreviaCerrar/.test(js)
      && /e.key !== 'Escape'/.test(js)
      && /e.target === previaModal/.test(js), 'sin cierre completo');
check('y el salto es instantaneo (sin animacion, que no llegaba a ejecutarse)',
      !/behavior:\s*'smooth'/.test(js.split('function correoPrevia')[1].slice(0, 900)),
      'con animacion suave no se movia');

console.log('\n' + '═'.repeat(64) + '\n  fallos: ' + fallos + '\n' + '═'.repeat(64));
process.exit(fallos ? 1 : 0);
