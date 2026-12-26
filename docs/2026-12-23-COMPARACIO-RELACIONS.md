# LibraryDS — Comparació de relacions: FreeLLMAPI vs coaparició inferida

23/12/2026, a petició d'Albert. **Local, res desplegat per aquest flux.**
Cost 0 €. Cap manuscrit d'Albert ni de Dídac enviat fora: 6 textos
sintètics (2 ca, 2 es, 2 en) amb una relació coneguda cadascun i
parelles negatives que coapareixen sense relació tipada.
Codi: `backend/comparacio_relacions.py`, proves
`backend/pruebas_comparacio_relacions.py` (31/31).

## Resultats mesurats

| Via | Parelles gold | Tipus correcte | Falsos tipus | Perdudes | Evidència vàlida | Temps |
|---|---|---|---|---|---|---|
| Coaparició inferida (local) | 6/6 | 6/6 | 0 | 0 | 27/27 | ~10 ms total |
| Semàntica FreeLLMAPI (VPS, 1a passada) | 1/6 | 1/6 | 0 | 5/6 | 2/2 | ~8,8 s |
| Semàntica FreeLLMAPI (2a passada, candidats concrets) | 0/6 | 0/6 | 0 | 6/6 | 0/0 | ~9,6 s |
| Combinació | 6/6 | 6/6 (+1 semàntica) | 0 | 0 | 29/29 | base + espera |

## Per què la semàntica rendeix tan poc via FreeLLMAPI

Mesurat a la VPS (servei actiu, càrrega 0,09–0,17, RAM lliure de
sobra; la VPS no pateix):

- El model «auto» i els gpt-oss són de raonament: filtren el
  pensament en anglès i amb `max_tokens=600` sovint no arriben al
  JSON (`respuesta_invalida` en 5/6 casos la primera passada).
- Amb 2.000 tokens arriba JSON però amb evidència inventada
  («Al seguir Jordi es girava al Misterat…», text que no existeix):
  la porta d'evidència literal ho rebutja, com ha de ser.
- `reasoning_effort` no s'accepta per aquesta via (400) i el límit
  gratuït dona 429 en ràfega.
- Falsos positius: 0 en totes les passades. No menteix perquè la
  porta d'evidència no el deixa; simplement gairebé no produeix.

Correccions fetes arran de la mesura (`motor_semantico.py`, còpia
prèvia a `backup-20261223-comparacio/`): extreure l'últim objecte
JSON amb «afirmaciones» quan el model filtra raonament abans, i
provar el següent candidat FreeLLMAPI si la resposta no porta JSON.
Proves del motor: 64/64, 0 falsos positius.

## Decisió amb dades

**Guanya la coaparició marcada inferida com a base**, i la combinació
és: coaparició sempre (instantània, evidència exacta, 0 falsos) +
semàntica només com a proposta etiquetada (`semantica_proposta`)
quan passa la porta d'evidència literal, mai substituint la base ni
aplicant-se sense acceptació de l'autor. Implementat a
`comparacio_relacions.combinar()` i provat (31/31).

Llindar per reconsiderar-ho: un proveïdor gratuït que torni JSON net
sense raonament filtrat en ≥5/6 casos d'aquest banc. Fins llavors,
prometre relacions semàntiques seria maquillatge.

## Llest per desplegar com a prova controlada

Fitxers: `backend/motor_semantico.py` (correcció JSON/candidats),
`backend/comparacio_relacions.py`,
`backend/pruebas_comparacio_relacions.py`. Sense canvis de dades ni
de UI. Rollback: restaurar `backup-20261223-comparacio/motor_semantico.py`.
