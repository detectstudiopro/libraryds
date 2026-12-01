#!/usr/bin/env python3
"""Genera los esquemas SVG del manual de LibraryDS (paleta marrón y crema).

Sin dependencias externas: SVG escrito a mano. Los esquemas SON ilustraciones
explicativas (no capturas): la carpeta deja sitio para las capturas reales de
la versión publicada (img/capturas/), que se añaden cuando se puedan tomar.

Uso:  python3 herramientas/manual_esquemas.py
Sale: frontend/manual/img/esquema-*.svg
"""
import os

BASE = os.path.dirname(os.path.abspath(__file__))
SALIDA = os.path.join(BASE, "..", "frontend", "manual", "img")

MARRON = "#3e2723"
MARRON_CLARO = "#5d4037"
CREMA = "#faf6e9"
CREMA_SOMBRA = "#f5f0ea"
ORO = "#b59244"
BORDE = "#d7ccc8"
TEXTO = "#4e342e"
GRIS = "#8d6e63"


def _svg(ancho, alto, cuerpo):
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" '
            'viewBox="0 0 %d %d" role="img">\n%s</svg>\n'
            % (ancho, alto, ancho, alto, cuerpo))


def _caja(x, y, w, h, relleno=CREMA, trazo=BORDE, rx=8, extra=""):
    return ('<rect x="%d" y="%d" width="%d" height="%d" rx="%d" '
            'fill="%s" stroke="%s" stroke-width="1.5" %s/>\n'
            % (x, y, w, h, rx, relleno, trazo, extra))


def _txt(x, y, s, tam=13, color=TEXTO, peso="normal", ancla="start"):
    return ('<text x="%d" y="%d" font-family="Georgia,serif" font-size="%d" '
            'fill="%s" font-weight="%s" text-anchor="%s">%s</text>\n'
            % (x, y, tam, color, peso, ancla, s))


def esquema_login():
    c = ""
    c += _caja(300, 60, 320, 300, relleno=CREMA_SOMBRA, trazo=BORDE, rx=14)
    c += _caja(300, 60, 320, 74, relleno=MARRON, trazo=MARRON, rx=14)
    c += _txt(380, 92, "📚 LibraryDS", 20, CREMA, "bold")
    c += _txt(380, 114, "Análisis literario y editorial", 11, "#d7ccc8")
    c += _txt(320, 168, "Usuario", 12, MARRON, "bold")
    c += _caja(320, 176, 280, 30, relleno="#ffffff", trazo=BORDE, rx=6)
    c += _txt(320, 216, "Contraseña", 12, MARRON, "bold")
    c += _caja(320, 224, 280, 30, relleno="#ffffff", trazo=BORDE, rx=6)
    c += _caja(320, 272, 280, 36, relleno=MARRON, trazo=MARRON, rx=8)
    c += _txt(460, 295, "Entrar", 14, CREMA, "bold", "middle")
    c += _txt(455, 340, "o activa tu Clave Pro", 11, GRIS, "normal", "middle")
    return _svg(920, 420, c)


def esquema_interfaz():
    c = ""
    c += _caja(40, 30, 840, 52, relleno=MARRON, trazo=MARRON, rx=10)
    c += _txt(60, 63, "📚 LibraryDS", 18, CREMA, "bold")
    c += _txt(690, 60, "Usuario: admin", 12, CREMA)
    c += _txt(790, 60, "⚙️", 14, CREMA)
    c += _txt(830, 60, "Cerrar sesión", 11, CREMA)
    c += _caja(40, 94, 840, 54, relleno=CREMA_SOMBRA, trazo=BORDE, rx=8)
    for i, g in enumerate(("PORTAPAPELES", "TEXTO", "PÁRRAFO", "INSERTAR",
                           "AYUDA")):
        c += _txt(70 + i * 165, 116, g, 10, MARRON_CLARO, "bold")
        c += _txt(70 + i * 165, 134, "botones…", 10, GRIS)
    c += _caja(40, 160, 160, 250, relleno=CREMA_SOMBRA, trazo=BORDE, rx=8)
    for i, n in enumerate(("📄 Documento", "📊 Editorial", "✨ Literario",
                           "🔤 Corrección", "🌐 Traducciones", "🤖 Análisis IA",
                           "💬 Consultas IA")):
        if i == 0:
            c += _caja(48, 168 + i * 34, 144, 30, relleno=MARRON, trazo=MARRON,
                       rx=6)
            c += _txt(58, 188 + i * 34, n, 12, CREMA)
        else:
            c += _txt(58, 188 + i * 34, n, 12, TEXTO)
    c += _caja(212, 160, 668, 250, relleno="#ffffff", trazo=BORDE, rx=8)
    c += _txt(232, 186, "Panel activo", 13, MARRON, "bold")
    c += _txt(232, 210, "Aquí se importa el documento, se analiza,", 11, GRIS)
    c += _txt(232, 228, "se corrige, se traduce y se exporta.", 11, GRIS)
    c += _txt(232, 262, "Preparar análisis", 11, MARRON, "bold")
    c += _caja(232, 270, 130, 26, relleno=MARRON, trazo=MARRON, rx=6)
    c += _txt(297, 288, "Preparar análisis", 11, CREMA, "bold", "middle")
    c += _caja(372, 270, 90, 26, relleno="#ffffff", trazo=ORO, rx=6)
    c += _txt(417, 288, "Borrar", 11, MARRON, "bold", "middle")
    return _svg(920, 460, c)


def esquema_flujo():
    pasos = [("1 · Entrar", "con tu cuenta,\nclave Pro o invitado"),
             ("2 · Importar", "txt, md, docx, pdf,\nrtf, odt o imagen (OCR)"),
             ("3 · Preparar análisis", "el documento queda\ncargado en el editor"),
             ("4 · Analizar", "editorial, literario,\ncorrección, IA…"),
             ("5 · Exportar", "docx, pdf, rtf, txt,\nimprimir o modo lectura")]
    c = ""
    x = 40
    for i, (t, s) in enumerate(pasos):
        c += _caja(x, 60, 150, 120, relleno=CREMA_SOMBRA, trazo=BORDE, rx=10)
        c += _txt(x + 75, 90, t, 13, MARRON, "bold", "middle")
        for j, linea in enumerate(s.split("\n")):
            c += _txt(x + 75, 116 + j * 18, linea, 10, GRIS, "normal", "middle")
        if i < 4:
            c += _txt(x + 168, 128, "→", 22, ORO, "bold")
        x += 175
    c += _txt(460, 230, "Mismo documento, todas las pestañas conservan su sitio",
              11, GRIS, "normal", "middle")
    return _svg(920, 260, c)


def esquema_roles():
    filas = [
        ("Administrador", "Todo lo anterior + gestión de usuarios, roles, "
                          "claves Pro y clave de IA desde ⚙️ → Servidor."),
        ("Pro", "Todas las funciones de análisis, corrección, traducción, "
                "IA y exportación. Se activa con una clave Pro."),
        ("Free", "Las mismas funciones de análisis y documentos. "
                 "Es el perfil habitual de lectura y trabajo."),
        ("Invitado", "Entrada de prueba sin cuenta: puede ver y probar "
                     "la aplicación con las funciones básicas."),
    ]
    c = ""
    y = 50
    for nombre, desc in filas:
        c += _caja(40, y, 840, 56, relleno=CREMA_SOMBRA, trazo=BORDE, rx=8)
        c += _caja(40, y, 180, 56, relleno=MARRON, trazo=MARRON, rx=8)
        c += _txt(130, y + 34, nombre, 13, CREMA, "bold", "middle")
        palabras = desc.split()
        linea, lineas = "", []
        for p in palabras:
            if len(linea + " " + p) > 95:
                lineas.append(linea)
                linea = p
            else:
                linea = (linea + " " + p).strip()
        lineas.append(linea)
        for j, l in enumerate(lineas[:3]):
            c += _txt(240, y + 24 + j * 17, l, 11, TEXTO)
        y += 64
    return _svg(920, y + 20, c)


def esquema_paleta():
    c = ""
    c += _caja(260, 60, 400, 44, relleno="#ffffff", trazo=ORO, rx=10)
    c += _txt(285, 88, "⌘  Escribe un comando o busca…", 13, GRIS)
    ops = ["Abrir documento", "Preparar análisis", "Exportar DOCX",
           "Modo lectura", "Traducir", "Glosario", "Imprimir"]
    y = 116
    for i, o in enumerate(ops):
        c += _caja(260, y, 400, 30,
                   relleno=CREMA if i == 0 else "#ffffff",
                   trazo=BORDE, rx=6)
        c += _txt(278, y + 20, o, 12, TEXTO)
        c += _txt(640, y + 20, "⌘K" if i == 0 else "", 10, GRIS)
        y += 34
    return _svg(920, y + 30, c)


def esquema_lectura():
    c = ""
    c += _caja(210, 40, 500, 300, relleno=CREMA_SOMBRA, trazo=BORDE, rx=12)
    c += _txt(240, 80, "Capítulo 1", 16, MARRON, "bold")
    for i in range(6):
        c += _txt(240, 112 + i * 22,
                  "━ " * (26 - i * 2), 11, "#bcaaa4")
    c += _txt(240, 262, "El texto a pantalla completa, sin ribbon ni paneles.",
              11, GRIS)
    c += _txt(240, 284, "Pulsa Escape para volver a la edición.", 11, GRIS)
    c += _caja(330, 310, 260, 26, relleno="#ffffff", trazo=BORDE, rx=6)
    c += _txt(460, 328, "Escape", 11, MARRON, "bold", "middle")
    return _svg(920, 380, c)


def esquema_captura_pendiente():
    c = ""
    c += _caja(260, 90, 400, 220, relleno="#ffffff", trazo=BORDE, rx=10)
    c += _caja(260, 90, 400, 46, relleno=CREMA_SOMBRA, trazo=BORDE, rx=10)
    c += _txt(460, 119, "Captura de la versión publicada", 12, GRIS,
              "normal", "middle")
    c += _txt(460, 170, "📷", 40, ORO, "normal", "middle")
    c += _txt(460, 216, "Se añade con la imagen real", 11, GRIS,
              "normal", "middle")
    c += _txt(460, 240, "de la pantalla correspondiente.", 11, GRIS,
              "normal", "middle")
    return _svg(920, 400, c)


def main():
    os.makedirs(os.path.join(SALIDA, "capturas"), exist_ok=True)
    esquemas = {
        "esquema-login.svg": esquema_login(),
        "esquema-interfaz.svg": esquema_interfaz(),
        "esquema-flujo.svg": esquema_flujo(),
        "esquema-roles.svg": esquema_roles(),
        "esquema-paleta.svg": esquema_paleta(),
        "esquema-lectura.svg": esquema_lectura(),
        "captura-pendiente.svg": esquema_captura_pendiente(),
    }
    for nombre, svg in esquemas.items():
        with open(os.path.join(SALIDA, nombre), "w", encoding="utf-8") as f:
            f.write(svg)
        print("frontend/manual/img/" + nombre)


if __name__ == "__main__":
    main()
