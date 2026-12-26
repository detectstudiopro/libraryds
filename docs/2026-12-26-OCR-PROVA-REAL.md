# Prova OCR real en producció — 26/12/2026

Primera verificació de l'OCR en viu (pendent núm. 4 de `PENDIENTES.md`),
amb foto real aportada per l'autor: versos en català amb lletra gòtica
impresa sobre paper pergamí, foto de mòbil (649 KB).

## Camí provat

El mateix de l'app per a imatge solta (`_texto_de_imagen` a `app.py`):
motor universal `ocr_orquestador.analizar_imagen(usar_ia=False)` a la VPS
de producció, sense IA. Motor que va respondre: **RapidOCR**. Temps: **5,0 s**.
3 regions detectades. Producció no modificada (foto a `/tmp` de la VPS).

## Resultat: fluix amb lletra gòtica

- 133 paraules reals → 116 llegides; **72 exactes (54 %)**, sense comptar
  accents.
- **3 línies senceres perdudes**: «aquest ram ell m'ha lliurat»,
  «per deixar-te anar a l'altar» i «i recorda el que et diré».
- Confusions sistemàtiques de la gòtica: v→b («vaig»→«baig», «vers»→«bers»,
  «avui»→«abui»), c→t/r («content»→«tontent», «acceptar»→«ateptar»),
  accents perduts («il·lusió»→«il.lusio»).
- La línia en majúscules gòtiques, il·legible: «AQUEST DIA SEMPRE EL
  RECORDARÉ» → «ARUCSL DJA SEARC CI RECDRARE». La signatura «Albert» →
  «allbert».
- Bé: estructura de paràgrafs conservada, idioma detectat català al bloc
  principal, i paraules corrents («explico», «quedar», «bategant», «goig»,
  «missatger», «felicitat») llegides exactes.

## Conclusió honesta

L'OCR de producció funciona i és ràpid, però **no és fiable amb lletra
gòtica/decorativa**: poc més de la meitat de paraules exactes i línies
perdudes sense avís. Per a text imprès normal queda per provar. La via
d'OCR profund amb visió (`/ocr/profundo`) no s'ha provat en aquesta prova.
No presentar l'OCR com a verificat en general: verificat només aquest cas,
amb resultat fluix.
