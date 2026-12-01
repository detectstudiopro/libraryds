# -*- coding: utf-8 -*-
"""Sustituye el patrón frágil `setdefault(LDS_DATOS, mkdtemp(...))` por
`aislar_datos.aislar(...)` en las baterías de LibraryDS.

Corrige la raíz del problema: con LDS_DATOS vacía el aislamiento desaparecía
en silencio y las pruebas tocaban los DATOS REALES.

Uso: python3 herramientas/parchear_aislamiento.py [--seco]
"""
import re
import sys
import os

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARCHIVOS = [
    "pruebas_admin_ia", "pruebas_calidad_escritor", "pruebas_calidad_manuscrito",
    "pruebas_diferencias", "pruebas_fiabilidad", "pruebas_groq",
    "pruebas_hojas", "pruebas_novedades", "pruebas_planificacion",
    "pruebas_servicios_externos", "pruebas_traduccion",
]

PATRON = re.compile(
    r'os\.environ\.setdefault\(\s*"LDS_DATOS"\s*,\s*'
    r'tempfile\.mkdtemp\(prefix="(lds_[a-z]+_)"\)\s*\)')
REEMPLAZO = ('import aislar_datos                                   # noqa: E402\n'
             'aislar_datos.aislar("{p}")')

def main():
    seco = "--seco" in sys.argv
    cambiados = 0
    for nombre in ARCHIVOS:
        ruta = os.path.join(RAIZ, "backend", nombre + ".py")
        if not os.path.isfile(ruta):
            print("  !! no existe:", ruta)
            continue
        src = open(ruta, encoding="utf-8").read()
        if "aislar_datos.aislar(" in src:
            print("  = %s ya parcheado" % nombre)
            continue
        src2, n = PATRON.subn(lambda m: REEMPLAZO.format(p=m.group(1)), src)
        if n != 1:
            print("  !! %s: %d sustituciones (se esperaba 1)" % (nombre, n))
            continue
        if not seco:
            open(ruta, "w", encoding="utf-8").write(src2)
        print("  ✔ %s parcheado (%d sustitución)" % (nombre, n))
        cambiados += 1
    print("  %d ficheros %s" % (cambiados, "afectados (seco)" if seco else "modificados"))
    return 0

if __name__ == "__main__":
    sys.exit(main())