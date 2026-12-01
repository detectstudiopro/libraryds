#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Añade las claves i18n de los motivos literarios (v3.20.2) a es/ca/en.

Los mensajes que GENERA la aplicación deben estar traducidos, no solo los
textos de la interfaz (decisión D-007). Estas son las razones que publican los
detectores de `calidad_literaria.py`.
"""
import io
import json
import os

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

NUEVAS = {
    "lit_ritmo_monotono": {
        "es": "{n} frases con longitud muy parecida (media {media} palabras): "
              "la cadencia no varía. Puede ser intencional; compruébalo.",
        "ca": "{n} frases amb longitud molt semblant (mitjana {media} "
              "paraules): la cadència no varia. Pot ser intencional; "
              "comprova-ho.",
        "en": "{n} sentences of very similar length (average {media} words): "
              "the rhythm does not vary. It may be intentional; check it."},
    "lit_ritmo_ahogado": {
        "es": "{n} de {total} frases pasan de 35 palabras: el ritmo se ahoga. "
              "Partir alguna puede dar aire.",
        "ca": "{n} de {total} frases passen de 35 paraules: el ritme s'ofega. "
              "Partir-ne alguna pot donar aire.",
        "en": "{n} of {total} sentences run over 35 words: the rhythm "
              "suffocates. Splitting one may give it air."},
    "lit_apertura_repetida": {
        "es": "{n} frases empiezan por «{palabra}». Si es anáfora "
              "deliberada, es voz del autor; si no, uniformiza la cadencia.",
        "ca": "{n} frases comencen per «{palabra}». Si és anàfora "
              "deliberada, és veu de l'autor; si no, uniformitza la cadència.",
        "en": "{n} sentences start with \"{palabra}\". If it is deliberate "
              "anaphora, it is the author's voice; if not, it flattens the "
              "rhythm."},
    "lit_lenguaje_generico": {
        "es": "{n} de {total} palabras son abstractores ({pct}%): el texto se "
              "vuelve genérico. Sustituir algunas por datos concretos lo "
              "acercaría al lector.",
        "ca": "{n} de {total} paraules són abstractores ({pct}%): el text es "
              "torna genèric. Substituir-ne algunes per dades concretes "
              "l'acostaria al lector.",
        "en": "{n} of {total} words are abstractions ({pct}%): the text turns "
              "generic. Replacing some with concrete detail would bring it "
              "closer to the reader."},
    "lit_estereotipo": {
        "es": "«{patron}» es una fórmula muy usada: si no buscas ese eco, "
              "conviene reformularla.",
        "ca": "«{patron}» és una fórmula molt usada: si no busques aquest eco, "
              "convé reformular-la.",
        "en": "\"{patron}\" is a very common formula: unless you want that "
              "echo, it is worth rewording it."},
    "lit_transicion_repetida": {
        "es": "«{patron}» aparece {n} veces: la estructura se vuelve mecánica. "
              "Variar el enlace airearía los párrafos.",
        "ca": "«{patron}» apareix {n} vegades: l'estructura es torna mecànica. "
              "Variar l'enllaç airejaria els paràgrafs.",
        "en": "\"{patron}\" appears {n} times: the structure turns mechanical. "
              "Varying the link would give the paragraphs air."},
    "lit_explica_en_vez_de_mostrar": {
        "es": "«{patron}» resume el estado interior. Mostrarlo con un detalle "
              "concreto suele acercar más al lector; decide tú si es lo que "
              "buscas.",
        "ca": "«{patron}» resumeix l'estat interior. Mostrar-ho amb un detall "
              "concret solua acostar més al lector; decideix tu si és el que "
              "busques.",
        "en": "\"{patron}\" sums up an inner state. Showing it through a "
              "concrete detail usually brings the reader closer; it is your "
              "call."},
    "lit_dialogo_uniforme": {
        "es": "«{verbo}» aparece {n} de {total} incidencias de diálogo: las "
              "voces se uniformizan. Alternar el verbo (o quitarlo donde se "
              "sobreentienda) las diferenciaría.",
        "ca": "«{verbo}» apareix {n} de {total} incidències de diàleg: les "
              "veus s'uniformitzen. Alternar el verb (o treure'l on "
              "s'entengui) les diferenciaria.",
        "en": "\"{verbo}\" appears in {n} of {total} dialogue tags: the voices "
              "blend together. Varying the verb (or dropping it where it is "
              "implied) would set them apart."},
    "lit_registro_mezclado": {
        "es": "La frase mezcla registro formal y coloquial. Si es la voz de un "
              "personaje, es un acierto; si no, desentona.",
        "ca": "La frase barreja registre formal i col·loquial. Si és la veu "
              "d'un personatge, és un encert; si no, desentona.",
        "en": "The sentence mixes formal and colloquial register. If it is a "
              "character's voice, it works; if not, it clashes."},
}


def main():
    for idioma in ("es", "ca", "en"):
        ruta = os.path.join(RAIZ, "frontend", "idiomas", "%s.json" % idioma)
        with io.open(ruta, encoding="utf-8") as f:
            datos = json.load(f)
        anadidos = 0
        for clave, vals in NUEVAS.items():
            if clave not in datos:
                datos[clave] = vals[idioma]
                anadidos += 1
        with io.open(ruta, "w", encoding="utf-8") as f:
            json.dump(datos, f, ensure_ascii=False, indent=2)
            f.write("\n")
        print("  %s: %d claves (%d añadidas)"
              % (idioma, len(datos), anadidos))
    conjuntos = [set(json.load(io.open(os.path.join(
        RAIZ, "frontend", "idiomas", "%s.json" % i),
        encoding="utf-8")).keys()) for i in ("es", "ca", "en")]
    if conjuntos[0] == conjuntos[1] == conjuntos[2]:
        print("  paridad es/ca/en: OK (%d claves)" % len(conjuntos[0]))
        return 0
    print("  ¡DESPARIDAD!")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())