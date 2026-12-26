# -*- coding: utf-8 -*-
import comparacio_relacions as c

ok = fall = 0
def check(nom, cond):
    global ok, fall
    if cond: ok += 1; print("✓", nom)
    else: fall += 1; print("✗", nom)

for caso in c.CASOS:
    base, ms = c.coaparicio(caso)
    ev = c.evaluar(caso, base)
    check(caso["id"]+" gold trobat", ev["parelles_correctes"] == 1)
    check(caso["id"]+" tipus correcte", ev["tipus_correcte"] == 1)
    check(caso["id"]+" 0 falsos tipus", ev["falsos_positius_tipus"] == 0)
    check(caso["id"]+" evidència vàlida", ev["evidencia_valida"] == ev["evidencia_total"] > 0)
    comb = c.combinar(base, [])
    check(caso["id"]+" combinació sense semàntica = base", len(comb) == len(base))
sem_falsa = [dict(par=frozenset(("Marta","Pere")), tipo="casats",
                  certeza="explicito", pruebas=[])]
comb = c.combinar(c.coaparicio(c.CASOS[0])[0], sem_falsa)
check("semàntica etiquetada, no substitueix",
      any(r.get("font") == "semantica_proposta" for r in comb))
print(ok, "OK ·", fall, "fallades")
raise SystemExit(1 if fall else 0)
