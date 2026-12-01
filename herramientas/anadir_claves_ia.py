#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Añade las claves i18n de la Gestión de IA (v3.20.2) a es/ca/en con paridad."""
import json
import os

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NUEVAS = {
    "admin_ia_gest_prov_titulo": {
        "es": "Proveedores del router", "ca": "Proveïdors del router",
        "en": "Router providers"},
    "admin_ia_gest_prov_nota": {
        "es": "Estado comprobado por el router, no deducido de que exista una "
              "clave: ■ alguna clave funciona · ■ sin comprobar o fallo del "
              "proveedor · ■ clave rechazada.",
        "ca": "Estat comprovat pel router, no deduït de què existeixi una clau: "
              "■ alguna clau funciona · ■ sense comprovar o fallada del "
              "proveïdor · ■ clau rebutjada.",
        "en": "Status verified by the router, not inferred from a key existing: "
              "■ some key works · ■ unchecked or provider failure · ■ key "
              "rejected."},
    "admin_ia_gest_prov_ver": {
        "es": "🌐 Ver proveedores", "ca": "🌐 Veure proveïdors",
        "en": "🌐 View providers"},
    "admin_ia_gest_prov_sin": {
        "es": "Sin proveedores que mostrar.",
        "ca": "Sense proveïdors per mostrar.", "en": "No providers to show."},
    "admin_ia_gest_prov_claves": {
        "es": "claves", "ca": "claus", "en": "keys"},
    "admin_ia_gest_mod_ver": {
        "es": "🧩 Ver modelos", "ca": "🧩 Veure models", "en": "🧩 View models"},
    "admin_ia_gest_mod_sin": {
        "es": "Sin modelos que mostrar.", "ca": "Sense models per mostrar.",
        "en": "No models to show."},
    "admin_ia_gest_mod_activo": {
        "es": "activo", "ca": "actiu", "en": "enabled"},
    "admin_ia_gest_mod_inactivo": {
        "es": "inactivo", "ca": "inactiu", "en": "disabled"},
    "admin_ia_gest_mod_activar": {
        "es": "Activar modelo", "ca": "Activar model", "en": "Enable model"},
    "admin_ia_gest_mod_desactivar": {
        "es": "Desactivar modelo", "ca": "Desactivar model",
        "en": "Disable model"},
    "admin_ia_gest_sincronizar": {
        "es": "🔄 Sincronizar catálogo", "ca": "🔄 Sincronitzar catàleg",
        "en": "🔄 Sync catalog"},
    "admin_ia_gest_sincronizando": {
        "es": "Sincronizando el catálogo…", "ca": "Sincronitzant el catàleg…",
        "en": "Syncing catalog…"},
    "admin_ia_gest_sincronizado": {
        "es": "Catálogo sincronizado.", "ca": "Catàleg sincronitzat.",
        "en": "Catalog synced."},
    "admin_ia_gest_probar_todos": {
        "es": "🧪 Probar todos los modelos",
        "ca": "🧪 Provar tots els models", "en": "🧪 Test all models"},
    "admin_ia_gest_asig_titulo": {
        "es": "Asignación por función", "ca": "Assignació per funció",
        "en": "Assignment by function"},
    "admin_ia_gest_asig_nota": {
        "es": "Modelo que usa cada función de LibraryDS. Se aplica de verdad "
              "en las llamadas del backend: no es un selector decorativo.",
        "ca": "Model que fa servir cada funció de LibraryDS. S'aplica de debò "
              "a les crides del backend: no és un selector decoratiu.",
        "en": "Model each LibraryDS function uses. It really applies to backend "
              "calls: it is not a decorative selector."},
    "admin_ia_gest_asig_funcion": {
        "es": "Función:", "ca": "Funció:", "en": "Function:"},
    "admin_ia_gest_asig_consultas": {
        "es": "Consultas IA", "ca": "Consultes IA", "en": "AI queries"},
    "admin_ia_gest_asig_literario": {
        "es": "Análisis literario", "ca": "Anàlisi literari",
        "en": "Literary analysis"},
    "admin_ia_gest_asig_editorial": {
        "es": "Análisis editorial", "ca": "Anàlisi editorial",
        "en": "Editorial analysis"},
    "admin_ia_gest_asig_correccion": {
        "es": "Corrección", "ca": "Correcció", "en": "Proofreading"},
    "admin_ia_gest_asig_traduccion": {
        "es": "Traducción", "ca": "Traducció", "en": "Translation"},
    "admin_ia_gest_asig_modelo_ph": {
        "es": "identificador del modelo", "ca": "identificador del model",
        "en": "model identifier"},
    "admin_ia_gest_asig_guardar": {
        "es": "💾 Guardar asignación", "ca": "💾 Desar assignació",
        "en": "💾 Save assignment"},
}


def main():
    total = {}
    for idioma in ("es", "ca", "en"):
        ruta = os.path.join(RAIZ, "frontend", "idiomas", "%s.json" % idioma)
        with open(ruta, encoding="utf-8") as f:
            datos = json.load(f)
        anadidos = 0
        for clave, vals in NUEVAS.items():
            if clave not in datos:
                datos[clave] = vals[idioma]
                anadidos += 1
        # Se conserva el orden existente (los diccionarios están agrupados por
        # significado, no alfabéticamente): las claves nuevas van al final.
        with open(ruta, "w", encoding="utf-8") as f:
            json.dump(datos, f, ensure_ascii=False, indent=2)
            f.write("\n")
        total[idioma] = (len(datos), anadidos)
        print("  %s: %d claves (%d añadidas)" % (idioma, len(datos), anadidos))
    conjuntos = [set(json.load(open(os.path.join(
        RAIZ, "frontend", "idiomas", "%s.json" % i),
        encoding="utf-8")).keys()) for i in ("es", "ca", "en")]
    if conjuntos[0] == conjuntos[1] == conjuntos[2]:
        print("  paridad es/ca/en: OK (%d claves)" % len(conjuntos[0]))
    else:
        print("  ¡DESPARIDAD! revisar")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())