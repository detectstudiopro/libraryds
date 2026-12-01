# -*- coding: utf-8 -*-
"""Añade al generador las claves nuevas del bloque v2.8.2 (2ª tanda).

Solo inserta las que NO existan ya: muchas claves de cuenta y documento se
recuperaron en la consolidación v2.8.1 y el fallo real era que el código no
las usaba.
"""
import io
import json
import re
import sys

RUTA = 'despliegue/generar_diccionarios_i18n.py'

NUEVAS = {
    # ── Documento ────────────────────────────────────────────────────
    'doc_restaurado': (
        '{nombre} (restaurado de la sesión anterior)',
        '{nombre} (restaurat de la sessió anterior)',
        '{nombre} (restored from the previous session)'),
    'aviso_preparar_sin_texto': (
        'No hay texto que analizar. Carga o escribe un documento y vuelve a '
        'pulsar «Preparar texto».',
        'No hi ha text per analitzar. Carrega o escriu un document i torna a '
        'prémer «Preparar text».',
        'There is no text to analyse. Load or write a document and press '
        '“Prepare text” again.'),
    'dlg_preparar_analisis': ('🧠 Preparar análisis', '🧠 Preparar anàlisi',
                              '🧠 Prepare analysis'),

    # ── Idiomas del selector «Idioma del documento» ──────────────────
    'lang_es': ('Español', 'Espanyol', 'Spanish'),
    'lang_en': ('Inglés', 'Anglès', 'English'),
    'lang_ca': ('Catalán', 'Català', 'Catalan'),
    'lang_fr': ('Francés', 'Francès', 'French'),
    'lang_de': ('Alemán', 'Alemany', 'German'),
    'lang_it': ('Italiano', 'Italià', 'Italian'),
    'lang_pt': ('Portugués', 'Portuguès', 'Portuguese'),
    'lang_auto': ('Detección automática', 'Detecció automàtica',
                  'Automatic detection'),
    'lang_detectando': ('Detectando el idioma del documento…',
                        "Detectant l'idioma del document…",
                        'Detecting the document language…'),
    'lang_sin_documento': ('No hay documento cargado: no se puede detectar.',
                           'No hi ha cap document carregat: no es pot detectar.',
                           'No document loaded: it cannot be detected.'),
    'lang_explicacion': (
        'Este idioma lo usa la lectura en voz alta y el origen al traducir. '
        'En «Detección automática» se calcula en cada documento.',
        "Aquest idioma l'usa la lectura en veu alta i l'origen en traduir. En "
        "«Detecció automàtica» es calcula en cada document.",
        'This language is used for reading aloud and as the source when '
        'translating. In “Automatic detection” it is computed for each '
        'document.'),
    'lang_sin_senal': (
        'No hay señal suficiente para afirmar el idioma (texto corto o mezcla '
        'muy equilibrada).',
        "No hi ha senyal suficient per afirmar l'idioma (text curt o barreja "
        'molt equilibrada).',
        'There is not enough signal to confirm the language (short text or a '
        'very even mix).'),
    'lang_predominante': ('Idioma predominante:', 'Idioma predominant:',
                          'Predominant language:'),
    'lang_confianza': ('(confianza {n} %)', '(confiança {n} %)',
                       '(confidence {n} %)'),
    'lang_muestreo': (
        'Documento grande: análisis por muestreo de inicio, centro y final.',
        "Document gran: anàlisi per mostreig d'inici, centre i final.",
        'Large document: analysis by sampling the beginning, middle and end.'),

    # ── Modales del ribbon ───────────────────────────────────────────
    'dlg_pegar_texto': (
        'Por seguridad, el navegador puede bloquear el pegado automático.'
        '<br>Haz clic dentro del documento y usa Ctrl/Cmd+V.',
        "Per seguretat, el navegador pot bloquejar l'enganxament automàtic."
        '<br>Fes clic dins del document i usa Ctrl/Cmd+V.',
        'For security, the browser may block automatic pasting.<br>Click '
        'inside the document and use Ctrl/Cmd+V.'),
    'doc_sin_texto_primero': ('Carga o escribe un documento primero.',
                              'Carrega o escriu un document primer.',
                              'Load or write a document first.'),
    'rec_palabras': ('Palabras:', 'Paraules:', 'Words:'),
    'rec_caracteres': ('Caracteres:', 'Caràcters:', 'Characters:'),
    'rec_sin_espacios': ('(sin espacios: {n})', '(sense espais: {n})',
                         '(no spaces: {n})'),
    'rec_oraciones': ('Oraciones:', 'Oracions:', 'Sentences:'),
    'rec_parrafos': ('Párrafos:', 'Paràgrafs:', 'Paragraphs:'),
    'rec_tiempo': ('Tiempo de lectura est.:', 'Temps de lectura est.:',
                   'Est. reading time:'),
    'com_placeholder': ('Escribe el comentario sobre el documento…',
                        'Escriu el comentari sobre el document…',
                        'Write a comment about the document…'),
    'com_guardar': ('Guardar comentario', 'Guardar comentari',
                    'Save comment'),
    'cor_sin_problemas': ('Sin problemas ortográficos detectados. 🎉',
                          'Sense problemes ortogràfics detectats. 🎉',
                          'No spelling problems detected. 🎉'),
    'cor_aplicar': ('Aplicar correcciones al documento',
                    'Aplicar les correccions al document',
                    'Apply corrections to the document'),
    'lectura_salir': ('Salir de lectura (Esc)', 'Sortir de lectura (Esc)',
                      'Exit reading (Esc)'),

    # ── Ayuda del ribbon (una clave por grupo) ───────────────────────
    'ayuda_portapapeles': (
        'Portapapeles: cortar, copiar, pegar, deshacer y rehacer sobre el '
        'documento.',
        'Portaretalls: tallar, copiar, enganxar, desfer i refer sobre el '
        'document.',
        'Clipboard: cut, copy, paste, undo and redo on the document.'),
    'ayuda_texto': (
        'Texto: fuente, tamaño, negrita, cursiva, subrayado, tachado, color y '
        'resaltado.',
        'Text: font, mida, negreta, cursiva, subratllat, tatxonat, color i '
        'ressaltat.',
        'Text: font, size, bold, italic, underline, strikethrough, colour and '
        'highlight.'),
    'ayuda_parrafo': ('Párrafo: alineaciones, sangrías, viñetas y numeración.',
                      'Paràgraf: alineacions, sagnies, vinyetes i numeració.',
                      'Paragraph: alignment, indents, bullets and numbering.'),
    'ayuda_estilos': ('Estilos: aplica Normal, Título, Título 1 y Título 2.',
                      'Estils: aplica Normal, Títol, Títol 1 i Títol 2.',
                      'Styles: apply Normal, Title, Heading 1 and Heading 2.'),
    'ayuda_revisar': (
        'Revisar: lectura en voz alta, ortografía, traducir, idioma, '
        'comentarios y recuento.',
        'Revisar: lectura en veu alta, ortografia, traduir, idioma, comentaris '
        'i recompte.',
        'Review: read aloud, spelling, translate, language, comments and word '
        'count.'),
    'ayuda_vistas': (
        'Vistas: Libro, Páginas y Tipografía cambian la presentación del '
        'documento.',
        'Vistes: Llibre, Pàgines i Tipografia canvien la presentació del '
        'document.',
        'Views: Book, Pages and Typography change how the document is '
        'presented.'),
    'ayuda_ayuda': ('Ayuda: abre esta pantalla.', 'Ajuda: obre aquesta '
                    'pantalla.', 'Help: opens this screen.'),
    'ayuda_formato': (
        'El formato real se guarda con el documento; el análisis (Editorial, '
        'Literario, Corrección…) se calcula sobre el texto.',
        "El format real es guarda amb el document; l'anàlisi (Editorial, "
        'Literària, Correcció…) es calcula sobre el text.',
        'The real formatting is saved with the document; the analysis '
        '(Editorial, Literary, Proofreading…) is computed on the text.'),

    # ── Glosario ─────────────────────────────────────────────────────
    'glosario_vacio_texto': (
        'Aún no hay entradas. Añade términos, nombres propios, personajes o '
        'lugares para tenerlos a mano al traducir.',
        'Encara no hi ha entrades. Afegeix termes, noms propis, personatges o '
        'llocs per tenir-los a mà en traduir.',
        'There are no entries yet. Add terms, proper names, characters or '
        'places to have them at hand when translating.'),
    'glosario_tipo_termino': ('Término', 'Terme', 'Term'),
    'glosario_tipo_propio': ('Nombre propio', 'Nom propi', 'Proper name'),
    'glosario_tipo_personaje': ('Personaje', 'Personatge', 'Character'),
    'glosario_tipo_lugar': ('Lugar', 'Lloc', 'Place'),
    'glosario_tipo_variante': ('Variante', 'Variant', 'Variant'),
    'glosario_tipo_definicion': ('Definición', 'Definició', 'Definition'),
    'glosario_tipo_nota': ('Nota', 'Nota', 'Note'),
    'glosario_quitar': ('Quitar {termino}', 'Treure {termino}',
                        'Remove {termino}'),

    # ── Indicadores de autoría IA ────────────────────────────────────
    'ia_ind_variabilidad': ('Variabilidad de frases', 'Variabilitat de frases',
                            'Sentence variability'),
    'ia_ind_ttr': ('Riqueza léxica (TTR)', 'Riquesa lèxica (TTR)',
                   'Lexical richness (TTR)'),
    'ia_ind_inicios': ('Inicios repetidos', 'Inicis repetits',
                       'Repeated openings'),
    'ia_ind_conectores': ('Densidad de conectores', 'Densitat de connectors',
                          'Connector density'),

    # ── Ventana «Mi cuenta» (las que faltan) ─────────────────────────
    'cuenta_pestana': ('Mi cuenta', 'El meu compte', 'My account'),
    'cuenta_correo_lbl': ('correo:', 'correu:', 'email:'),
    'cuenta_rol_lbl': ('rol:', 'rol:', 'role:'),
    'cuenta_sin_acceso': ('(sin acceso)', '(sense accés)', '(no access)'),
    'cuenta_vincular': ('Vincular', 'Vincular', 'Link'),
    'cuenta_oauth_texto': (
        'Vincular Google o Apple demuestra que controlas ambas identidades: '
        'se hace desde aquí, con tu sesión abierta.',
        'Vincular Google o Apple demostra que controles ambdues identitats: es '
        "fa des d'aquí, amb la sessió oberta.",
        'Linking Google or Apple proves you control both identities: it is '
        'done from here, with your session open.'),
    'cuenta_contrasena': ('Contraseña', 'Contrasenya', 'Password'),
    'cuenta_sesiones': ('Sesiones', 'Sessions', 'Sessions'),
    'cuenta_confirm_cerrar': (
        '¿Cerrar la sesión de todos los demás dispositivos?\n\n'
        'Tendrán que volver a entrar. Esta sesión sigue abierta.',
        'Vols tancar la sessió de tots els altres dispositius?\n\n'
        'Hauran de tornar a entrar. Aquesta sessió segueix oberta.',
        'Sign out all other devices?\n\n'
        'They will have to sign in again. This session stays open.'),
    'cuenta_sesiones_ok': ('Sesiones cerradas: {n}.', 'Sessions tancades: {n}.',
                           'Sessions closed: {n}.'),
    'cuenta_no_pudo': ('No se pudo: {error}', "No s'ha pogut: {error}",
                       'Could not: {error}'),
}

# ── paleta de acciones (se lee del propio script.js) ──────────────────
TRAD_ACCION = {
    'Documento': ('Documento', 'Document', 'Document'),
    'Análisis editorial': ('Análisis editorial', 'Anàlisi editorial',
                           'Editorial analysis'),
    'Análisis literario': ('Análisis literario', 'Anàlisi literària',
                           'Literary analysis'),
    'Corrección': ('Corrección', 'Correcció', 'Proofreading'),
    'Traducciones': ('Traducciones', 'Traduccions', 'Translations'),
    'Análisis de autoría IA': ('Análisis de autoría IA', 'Anàlisi d\'autoria IA',
                               'Authorship AI analysis'),
    'Consultas IA': ('Consultas IA', 'Consultes IA', 'AI queries'),
    'Preparar análisis': ('Preparar análisis', 'Preparar anàlisi',
                          'Prepare analysis'),
    'Seleccionar archivo': ('Seleccionar archivo', 'Seleccionar fitxer',
                            'Select file'),
    'Exportar documento': ('Exportar documento', 'Exportar document',
                           'Export document'),
    'Borrar documento': ('Borrar documento', 'Esborrar document',
                         'Delete document'),
    'Corregir ortografía': ('Corregir ortografía', 'Corregir ortografia',
                            'Correct spelling'),
    'Corregir puntuación': ('Corregir puntuación', 'Corregir puntuació',
                            'Correct punctuation'),
    'Traducir': ('Traducir', 'Traduir', 'Translate'),
    'Contar palabras': ('Contar palabras', 'Comptar paraules', 'Count words'),
    'Leer en voz alta': ('Leer en voz alta', 'Llegir en veu alta',
                         'Read aloud'),
    'Ayuda': ('Ayuda', 'Ajuda', 'Help'),
    'Administración': ('Administración', 'Administració', 'Administration'),
}
TRAD_CAT = {
    'Ir a': ('Ir a', 'Anar a', 'Go to'),
    'Documento': ('Documento', 'Document', 'Document'),
    'Corrección': ('Corrección', 'Correcció', 'Proofreading'),
    'Traducción': ('Traducción', 'Traducció', 'Translation'),
    'Aplicación': ('Aplicación', 'Aplicació', 'Application'),
}


def slug(txt):
    t = txt.lower()
    for a, b in (('á', 'a'), ('é', 'e'), ('í', 'i'), ('ó', 'o'),
                 ('ú', 'u'), ('ü', 'u'), ('ñ', 'n')):
        t = t.replace(a, b)
    return re.sub(r'[^a-z0-9]+', '_', t).strip('_')


def main():
    for texto, cat, _p, _s, _a in json.load(open('/tmp/lds_paleta.json',
                                                 encoding='utf-8')):
        NUEVAS.setdefault('acc_' + slug(texto), TRAD_ACCION[texto])
        NUEVAS.setdefault('cat_' + slug(cat), TRAD_CAT[cat])

    t = io.open(RUTA, encoding='utf-8').read()
    existentes = set(re.findall(r'^\s{4}"([a-z_0-9]+)":\s*\(', t, re.M))
    faltan = {k: v for k, v in NUEVAS.items() if k not in existentes}
    if not faltan:
        print('  no hay claves nuevas que añadir')
        return 0
    # construcción: una línea por clave, partiendo las traducciones largas
    bloque = []
    for clave, trio in faltan.items():
        partes = []
        for valor in trio:
            v = valor.replace('\\', '\\\\').replace('"', '\\"')
            v = v.replace('\n', '\\n')
            partes.append(f'"{v}"')
        bloque.append(f'    "{clave}": (' + parts_join(partes) + '),')
    ins = '\n\n    # ── v2.8.2 (2ª tanda): documento, ribbon, glosario, cuenta,\n' \
          '    #    indicadores IA y paleta de acciones ──────────────────────\n' + '\n'.join(bloque)
    cierre = t.rindex('\n}')
    t = t[:cierre] + ins + '\n}' + t[cierre + 3:]
    io.open(RUTA, 'w', encoding='utf-8').write(t)
    print(f'  claves nuevas añadidas: {len(faltan)}')
    return 0


def parts_join(partes):
    """Junta las tres traducciones partiendo líneas largas (>66 caracteres)."""
    es, ca, en = partes
    if max(len(x) for x in partes) <= 66:
        return ', '.join(partes)
    return '\n        ' + es + ',\n        ' + ca + ',\n        ' + en + '\n    '


sys.exit(main())
