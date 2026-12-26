# -*- coding: utf-8 -*-
"""Comparació relacions: coaparició inferida (local) vs semàntica FreeLLMAPI.

Mateixos textos sintètics ca/es/en amb relacions conegudes (gold).
Cap manuscrit d'Albert ni de Dídac. Cost 0 €.
Combinació: coaparició com a base sempre; semàntica només com a
proposta etiquetada amb evidència literal vàlida.
"""
import time, unicodedata

CASOS = [
 dict(id="ca1", idioma="ca", nombres=["Marta","Jordi","Laia","Pere"],
  texto=("Marta era la germana de Jordi i ho deia sempre rient. "
   "Marta i Laia entrenaven juntes cada matí al gimnàs del barri. "
   "Jordi va ajudar Pere a carregar les caixes del mercat. "
   "Laia mirava Marta amb admiració mentre Pere parlava amb Jordi del preu."),
  gold={frozenset(("Marta","Jordi")):"germana"},
  negatius={frozenset(("Marta","Pere")), frozenset(("Laia","Pere"))}),
 dict(id="ca2", idioma="ca", nombres=["Oriol","Núria","Marc"],
  texto=("Oriol era el pare de Núria, i n'estava molt orgullós. "
   "Núria i Marc estudiaven junts a la biblioteca cada tarda. "
   "Marc va saludar Oriol a la porta sense conèixer-lo de res."),
  gold={frozenset(("Oriol","Núria")):"pare"},
  negatius={frozenset(("Oriol","Marc"))}),
 dict(id="es1", idioma="es", nombres=["Lucía","Diego","Carmen","Raúl"],
  texto=("Lucía era la hermana de Diego desde siempre. "
   "Lucía y Carmen cosían juntas en el taller de la esquina. "
   "Diego vendió su bicicleta a Raúl en el mercado. "
   "Carmen observaba a Lucía mientras Raúl hablaba con Diego."),
  gold={frozenset(("Lucía","Diego")):"hermana"},
  negatius={frozenset(("Lucía","Raúl")), frozenset(("Carmen","Raúl"))}),
 dict(id="es2", idioma="es", nombres=["Tomás","Elena","Pablo"],
  texto=("Tomás era el marido de Elena y lo repetía en cada cena. "
   "Elena y Pablo preparaban el examen en la cocina. "
   "Pablo cruzó la calle y saludó a Tomás de lejos."),
  gold={frozenset(("Tomás","Elena")):"marido"},
  negatius={frozenset(("Tomás","Pablo"))}),
 dict(id="en1", idioma="en", nombres=["Alice","Henry","Clara","George"],
  texto=("Alice was the sister of Henry, as everyone in the village knew. "
   "Alice and Clara practised piano together every morning. "
   "Henry sold his horse to George at the fair. "
   "Clara watched Alice while George talked with Henry."),
  gold={frozenset(("Alice","Henry")):"sister"},
  negatius={frozenset(("Alice","George")), frozenset(("Clara","George"))}),
 dict(id="en2", idioma="en", nombres=["Mary","John","Peter"],
  texto=("Mary was the mother of John and proud of it. "
   "John and Peter played chess in the garden. "
   "Peter waved at Mary from across the street."),
  gold={frozenset(("Mary","John")):"mother"},
  negatius={frozenset(("Mary","Peter"))}),
]

def _plegar(s):
    return "".join(c for c in unicodedata.normalize("NFD", s.lower())
                   if unicodedata.category(c) != "Mn")

def coaparicio(caso):
    """Via real de libro_completo._consolidar_relaciones."""
    import libro_completo as lc
    texto = caso["texto"]
    estado = {"texto": texto,
              "secciones": [{"indice": 0, "inicio": 0, "fin": len(texto)}]}
    personajes = [{"datos": {"nombre": n}} for n in caso["nombres"]]
    escenas = [{"datos": {"capitulo": 0, "inicio": 0, "fin": len(texto),
                "personajes_nombres": caso["nombres"]}}]
    t0 = time.time()
    props = lc._consolidar_relaciones(estado, estado["secciones"],
                                      personajes, escenas)
    ms = (time.time() - t0) * 1000
    salida = []
    for p in props:
        d = p["datos"]
        salida.append(dict(par=frozenset((d["origen_nombre"],
                                          d["destino_nombre"])),
            tipo=d["tipo_relacion"], certeza=p["certeza"],
            pruebas=p["pruebas"]))
    return salida, ms

def semantica(caso, proveedor="freellmapi"):
    import motor_semantico as ms_
    sol = ms_.crear_solicitud("relaciones", texto=caso["texto"],
        objetivo=", ".join(caso["nombres"]), idioma=caso["idioma"],
        modo_privado=False)
    t0 = time.time()
    res = ms_.ejecutar(sol, confirmacion=dict(confirmado=True,
        proveedor=proveedor, techo_coste_eur=0, techo_caracteres=12000))
    ms = (time.time() - t0) * 1000
    salida = []
    for a in res.get("afirmaciones", []) or res.get("propuestas", []) or []:
        txt = a.get("texto", "")
        noms = [n for n in caso["nombres"]
                if _plegar(n) in _plegar(txt)]
        if len(noms) >= 2:
            salida.append(dict(par=frozenset(noms[:2]), tipo=txt,
                certeza=a.get("clase", ""), pruebas=a.get("evidencias", [])))
    return salida, ms, res.get("estado"), res.get("modelo")

def evaluar(caso, rels):
    gold, neg = caso["gold"], caso["negatius"]
    pares = {r["par"] for r in rels}
    tipades = {r["par"] for r in rels
               if _plegar(r["tipo"]) not in ("coaparicion", "coaparicio")}
    correctes = len(pares & set(gold))
    tipades_correctes = sum(1 for r in rels if r["par"] in gold
        and _plegar(gold[r["par"]]) in _plegar(r["tipo"]))
    falsos = sum(1 for r in rels if r["par"] in neg
        and _plegar(r["tipo"]) not in ("coaparicion", "coaparicio"))
    perdudes = len(set(gold) - pares)
    evid = sum(1 for r in rels for p in r["pruebas"]
               if isinstance(p, dict)
               and p.get("fragmento", "") in caso["texto"])
    evid_tot = sum(len(r["pruebas"]) for r in rels)
    return dict(relacions=len(rels), parelles_correctes=correctes,
        tipus_correcte=tipades_correctes, falsos_positius_tipus=falsos,
        perdudes=perdudes, evidencia_valida=evid, evidencia_total=evid_tot)

def combinar(base, sem):
    """Coaparició base + semàntica etiquetada; mai substitueix ni inventa."""
    salida = [dict(r, font="coaparicio") for r in base]
    vistos = {(r["par"], _plegar(r["tipo"])) for r in salida}
    for r in sem:
        if (r["par"], _plegar(r["tipo"])) in vistos:
            continue
        salida.append(dict(r, font="semantica_proposta",
                           certeza="inferida" if r["certeza"] != "explicito"
                           else "explicita_semantica"))
    return salida

def main():
    tot = {}
    for caso in CASOS:
        base, ms_b = coaparicio(caso)
        sem, ms_s, estado, modelo = semantica(caso)
        comb = combinar(base, sem)
        for nom, rels, ms in (("coaparicio", base, ms_b),
                              ("semantica", sem, ms_s),
                              ("combinacio", comb, ms_b + ms_s)):
            ev = evaluar(caso, rels)
            ev["ms"] = round(ms, 1)
            print(caso["id"], nom, ev, "estat_sem=", estado,
                  "model=", modelo)
            t = tot.setdefault(nom, dict(relacions=0, parelles_correctes=0,
                tipus_correcte=0, falsos_positius_tipus=0, perdudes=0,
                evidencia_valida=0, evidencia_total=0, ms=0))
            for k in t:
                t[k] += ev[k]
    print("TOTALS", tot)
    return tot

if __name__ == "__main__":
    main()
