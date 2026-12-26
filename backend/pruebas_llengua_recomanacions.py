#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bateria segona onada: llengua + recomanacions (2026-12-23).

Nivell forense: cada afirmació amb la prova executada. Corpus net
variat ca/es/en (narrativa, diàleg, periodisme, tècnic, recepta,
infantil, acadèmic, carta, esport, temps, jurídic, poesia) amb
recompte de falsos positius; errors plantats ca/es/en; client
LanguageTool contra un servidor simulat local (i contra l'absència);
llegibilitat per idioma; traducció local intentada de veritat
(Argos forçat, sense xarxa) + avaluador contra referència;
recomanacions amb opt-in persistent i correu desactivat.
"""
import json
import os
import sys
import tempfile
import threading
import urllib.parse
from datetime import date, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

os.environ["LDS_DATOS"] = tempfile.mkdtemp(prefix="lds_llengua_")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import correccion          # noqa: E402
import gramatica_ca        # noqa: E402
import legibilidad         # noqa: E402
import evaluacion_traduccion as evtrad  # noqa: E402
import recomendaciones as rec          # noqa: E402
import traductor                       # noqa: E402

OK, FALLOS = [], []


def comprobar(nombre, condicion, detalle=""):
    (OK if condicion else FALLOS).append(nombre)
    print(("  ✓ " if condicion else "  ✗ ") + nombre +
          ("" if condicion else " — " + str(detalle)[:300]))


# ═══ 1. CORPUS NET VARIAT: FALSOS POSITIUS COMPTATS ═══════════════════
print("== Corpus net variat (falsos positius) ==")
CORPUS_CA = [
    # narrativa
    "La Marta va obrir la finestra i va mirar el carrer buit. Feia "
    "fred, però el sol ja escalfava les teulades del poble i les "
    "orenetes tornaven als nius de sota el ràfec.",
    # diàleg
    "—Vindràs demà a la reunió? —va preguntar en Joan. —Si puc, sí; "
    "he de portar els llibres a la biblioteca i després aniré a veure "
    "la mare —va respondre ella mentre es posava l'abric.",
    # periodisme
    "L'ajuntament ha aprovat el pressupost de l'any vinent amb els "
    "vots de la majoria. L'oposició ha criticat la partida destinada "
    "a les obres del mercat, que començaran a la primavera.",
    # tècnic
    "El servidor desa una còpia de seguretat cada nit i comprova la "
    "integritat dels fitxers abans de tancar el procés. Si una "
    "comprovació falla, el sistema envia un avís a l'administrador.",
    # recepta
    "Poseu l'oli a la paella i, quan sigui calent, afegiu-hi la ceba "
    "tallada ben fina. Deixeu-la coure a foc lent durant deu minuts "
    "i remeneu-la de tant en tant perquè no s'enganxi.",
    # infantil
    "El conill petit vivia en un cau sota l'arbre gran. Cada matí "
    "sortia a buscar pastanagues i saludava els ocells, que li "
    "cantaven cançons des de les branques més altes.",
    # acadèmic
    "La hipòtesi que defensa l'article és que la memòria de treball "
    "limita la comprensió de les frases llargues. Les dades dels tres "
    "experiments són coherents amb aquesta interpretació.",
    # carta
    "Benvolguda Anna: t'escric per donar-te les gràcies per la teva "
    "ajuda de la setmana passada. Sense tu no hauria pogut acabar el "
    "treball a temps. Espero que ens veiem ben aviat.",
    # esport
    "L'equip local va guanyar per dos gols a un en un partit molt "
    "disputat. El gol de la victòria va arribar al minut vuitanta, "
    "quan l'afició ja començava a perdre l'esperança.",
    # temps
    "Demà farà sol a tot el país, amb temperatures que pujaran fins "
    "als vint-i-cinc graus a la costa. A la tarda poden aparèixer "
    "nuvolades al Pirineu, sense pluja prevista.",
    # jurídic
    "Les parts acorden que el contracte tindrà una durada de dos anys "
    "i que es podrà renovar per acord exprés. Qualsevol modificació "
    "s'haurà de fer per escrit i amb la signatura de totes dues.",
    # poesia (vers lliure)
    "El mar de nit guarda les llums del port. Les barques dormen i "
    "l'aigua repeteix, molt baixet, els noms de tots els que van "
    "marxar sense dir adeu.",
    # ciència divulgativa
    "Les abelles comuniquen la posició de les flors amb una dansa. "
    "L'angle del moviment indica la direcció respecte del sol i la "
    "durada assenyala la distància que cal recórrer.",
    # història
    "Al segle divuit, la ciutat va créixer més enllà de les muralles. "
    "Els nous barris van acollir artesans i comerciants que arribaven "
    "dels pobles de la comarca a buscar feina.",
]
fp_ca = []
for i, texto in enumerate(CORPUS_CA):
    errores = gramatica_ca.gramatica_ca(texto)
    if errores:
        fp_ca.append((i, [(e["regla"], e["palabra"]) for e in errores]))
comprobar("ca net variat: 0 falsos positius de gramàtica (%d textos)"
          % len(CORPUS_CA), not fp_ca, fp_ca)

CORPUS_ES = [
    "María abrió la ventana y miró la calle vacía. Hacía frío, pero "
    "el sol ya calentaba los tejados del pueblo y las golondrinas "
    "volvían a los nidos de debajo del alero.",
    "El ayuntamiento ha aprobado el presupuesto del año que viene con "
    "los votos de la mayoría. La oposición ha criticado la partida "
    "destinada a las obras del mercado.",
    "Pon el aceite en la sartén y, cuando esté caliente, añade la "
    "cebolla cortada muy fina. Déjala cocer a fuego lento durante "
    "diez minutos y remuévela de vez en cuando.",
    "El equipo local ganó por dos goles a uno en un partido muy "
    "disputado. El gol de la victoria llegó en el minuto ochenta, "
    "cuando la afición ya empezaba a perder la esperanza.",
    "Mañana hará sol en todo el país, con temperaturas que subirán "
    "hasta los veinticinco grados en la costa. Por la tarde pueden "
    "aparecer nubes en la sierra, sin lluvia prevista.",
    "Las partes acuerdan que el contrato tendrá una duración de dos "
    "años y que podrá renovarse por acuerdo expreso. Toda "
    "modificación deberá hacerse por escrito.",
]
fp_es = []
for i, texto in enumerate(CORPUS_ES):
    errores = [e for e in correccion.corregir(texto, idioma="es")
               if e["tipo"] == "gramática"]
    if errores:
        fp_es.append((i, [(e["regla"], e["palabra"]) for e in errores]))
comprobar("es net variat: 0 falsos positius de gramàtica (%d textos)"
          % len(CORPUS_ES), not fp_es, fp_es)

CORPUS_EN = [
    "Mary opened the window and looked at the empty street. It was "
    "cold, but the sun was already warming the roofs of the village "
    "and the swallows were returning to their nests.",
    "The council has approved next year's budget with the votes of "
    "the majority. The opposition has criticised the amount set "
    "aside for the market works, which will begin in spring.",
    "Put the oil in the pan and, when it is hot, add the finely "
    "chopped onion. Let it cook over a low heat for ten minutes and "
    "stir it from time to time so that it does not stick.",
]
fp_en = []
for i, texto in enumerate(CORPUS_EN):
    errores = correccion.corregir(texto, idioma="en")
    if errores:
        fp_en.append((i, [(e["regla"], e["palabra"]) for e in errores]))
comprobar("en net: 0 marques locals (%d textos; cobertura declarada)"
          % len(CORPUS_EN), not fp_en, fp_en)
# Les regles ca no s'apliquen a es/en (fabricarien falsos positius)
comprobar("gramatica_ca no actua sobre es/en",
          gramatica_ca.gramatica_ca(CORPUS_ES[0], idioma="es") == []
          and gramatica_ca.gramatica_ca(CORPUS_EN[0], idioma="en") == [])

# ═══ 2. ERRORS PLANTATS ═══════════════════════════════════════════════
print("== Errors plantats ca ==")
PLANTATS_CA = [
    ("Hi havien moltes persones a la plaça.", "ca_haver_hi"),
    ("Hi han dues cadires buides.", "ca_haver_hi"),
    ("Les casa del poble són blanques.", "ca_conc_det_plural"),
    ("Els llibre són a la taula.", "ca_conc_det_plural"),
    ("La cases del carrer són velles.", "ca_conc_det_singular"),
    ("El ciutat és gran.", "ca_conc_genere"),
    ("La moment ha arribat.", "ca_conc_genere"),
    ("Ell són alts.", "ca_conc_subjecte_verb"),
    ("Elles és baixes.", "ca_conc_subjecte_verb"),
    ("Jo té temps de sobres.", "ca_conc_subjecte_verb"),
    ("Nosaltres tenen paciència.", "ca_conc_subjecte_verb"),
    ("La gent són amables.", "ca_conc_gent"),
    ("Vaig comprar lo demà.", "ca_pronom_sense_guio"),
    ("Vull fer ho bé i anar hi aviat.", "ca_pronom_sense_guio"),
    ("Sen va anar sense dir res.", "ca_sen"),
    ("Li ho va donar ahir.", "ca_li_ho"),
    ("Diu de que vindrà demà.", "ca_dequeisme"),
    ("Ho fa per a que el vegin.", "ca_per_a_que"),
    ("Des de que va arribar, tot ha canviat.", "ca_des_de_que"),
    ("Abans de que surti el sol, marxarem.", "ca_abans_de_que"),
    ("Vindrà amb jo a la festa.", "ca_pronom_tonic"),
    ("Tinc que anar-hi ara mateix.", "ca_tenir_que"),
    ("Hi ha que fer-ho avui.", "ca_hi_ha_que"),
    ("Lo que vull és descansar.", "ca_lo_neutre"),
    ("Dos persones esperaven a la porta.", "ca_dos_dues"),
    ("Dues llibres són meus.", "ca_dos_dues"),
    ("Un altre casa seria millor.", "ca_altre_altra"),
    ("Això es veritat.", "ca_es_verb"),
    ("Ells son alts i forts.", "ca_son_verb"),
    ("Vull mes pa, si us plau.", "ca_mes"),
    ("No sé que fer amb això.", "ca_que_interrogatiu"),
    ("Per que vens tan tard?", "ca_per_que"),
    ("Ell és cansat després del partit.", "ca_ser_estar"),
    ("La escola del poble és nova.", "ca_apostrofacio"),
    ("És a prop de octubre.", "ca_apostrofacio"),
    ("La l'casa és gran.", "ca_apostrofacio_indeguda"),
]
detectats = 0
for texto, regla in PLANTATS_CA:
    reglas = [e["regla"] for e in gramatica_ca.gramatica_ca(texto)]
    if regla in reglas:
        detectats += 1
    else:
        comprobar("plantat ca %s: %s" % (regla, texto), False, reglas)
comprobar("plantats ca detectats %d/%d" % (detectats, len(PLANTATS_CA)),
          detectats == len(PLANTATS_CA))

print("== Errors plantats es (motor existent) ==")
PLANTATS_ES = [
    ("Habían muchas personas en la plaza.", "haber_impersonal"),
    ("Los niños es altos y fuertes.", "conc_sujeto_verbo"),
    ("Pienso de que vendrá mañana.", "dequeismo"),
]
# «Las casa» depèn del lèxic (existe «casas»): en local el lèxic és
# absent i no es pot donar per bo ni per dolent; es declara.
_estado_lex = correccion.estado_lexico("es")
print("    lèxic es local:", _estado_lex)
if _estado_lex["disponible"]:
    PLANTATS_ES.append(("Las casa del pueblo son blancas.",
                        "conc_numero_det"))
else:
    print("    OMITIDA conc_numero_det es: lèxic absent en local "
          "(verificable només amb backend/datos/ de producció)")
for texto, regla in PLANTATS_ES:
    reglas = [e["regla"] for e in correccion.corregir(texto, idioma="es")]
    comprobar("plantat es %s" % regla, regla in reglas, reglas)

# ═══ 3. LANGUAGETOOL: SIMULAT, ABSENT I DESACTIVAT ════════════════════
print("== LanguageTool opcional ==")


class _LTSimulado(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        cuerpo = b"[]"
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def do_POST(self):
        datos = urllib.parse.parse_qs(
            self.rfile.read(int(self.headers["Content-Length"])).decode())
        texto = datos.get("text", [""])[0]
        matches = []
        for token, sugerencia in (("goed", "went"), ("teh", "the"),
                                  ("recieve", "receive")):
            pos = texto.find(token)
            if pos >= 0:
                matches.append({
                    "offset": pos, "length": len(token),
                    "message": "Possible spelling mistake found.",
                    "replacements": [{"value": sugerencia}],
                    "context": {"text": texto[max(0, pos - 10):
                                              pos + len(token) + 10],
                                "offset": min(10, pos), "length": len(token)},
                    "rule": {"id": "MORFOLOGIK_RULE_EN_US",
                             "category": {"id": "TYPOS"}}})
        cuerpo = json.dumps({"matches": matches}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)


servidor = ThreadingHTTPServer(("127.0.0.1", 0), _LTSimulado)
threading.Thread(target=servidor.serve_forever, daemon=True).start()
puerto = servidor.server_address[1]
os.environ["LDS_LANGUAGETOOL_URL"] = \
    "http://127.0.0.1:%d/v2/check" % puerto
correccion._LT_ESTADO_CACHE.update({"cuando": 0.0, "estado": None})
correccion._CACHE_REVISION.clear()
estado = correccion.estado_languagetool(forzar=True)
comprobar("LT simulat: sonda disponible", estado["disponible"], estado)
r = correccion.revisar("Yesterday I goed to teh market to recieve "
                       "the letter.", idioma="en")
reglas_lt = [e for e in r["errores"] if e["tipo"] == "languagetool"]
comprobar("plantats en via LT: 3 avisos barrejats",
          len(reglas_lt) == 3, r["errores"])
comprobar("LT usado declarat i als motors",
          r["languagetool"]["usado"] and "languagetool" in r["motores"]
          and not any(a["codigo"] == "languagetool_no_disponible"
                      for a in r["avisos"]), r["languagetool"])
# Fragmentació amb offset: plantat més enllà de 20.000 caràcters
largo = ("The house was quiet and the garden was green. " * 600
         + "Then he goed home.")
r = correccion.revisar(largo, idioma="en")
lt_largo = [e for e in r["errores"] if e["tipo"] == "languagetool"]
comprobar("LT fragments: offset correcte més enllà de 20k",
          len(lt_largo) == 1
          and largo[lt_largo[0]["offset"]:
                    lt_largo[0]["offset"] + 4] == "goed", lt_largo)
# Sostre parcial declarat
os.environ["LDS_LANGUAGETOOL_MAX_CHARS"] = "5000"
correccion._CACHE_REVISION.clear()
r = correccion.revisar(largo, idioma="en")
comprobar("LT parcial declarat amb avís",
          r["languagetool"]["parcial"]
          and any(a["codigo"] == "languagetool_parcial"
                  for a in r["avisos"]), r["languagetool"])
del os.environ["LDS_LANGUAGETOOL_MAX_CHARS"]
servidor.shutdown()

# Absent: degradació declarada, regles locals vives
os.environ["LDS_LANGUAGETOOL_URL"] = "http://127.0.0.1:9/v2/check"
correccion._LT_ESTADO_CACHE.update({"cuando": 0.0, "estado": None})
correccion._CACHE_REVISION.clear()
r = correccion.revisar("Hi havien moltes persones a la escola.",
                       idioma="ca")
comprobar("LT absent: avís visible + gramàtica ca viva",
          any(a["codigo"] == "languagetool_no_disponible"
              for a in r["avisos"])
          and any(e["regla"] == "ca_haver_hi" for e in r["errores"])
          and "languagetool" not in r["motores"]
          and "gramatica_ca" in r["motores"], r["avisos"])
comprobar("cobertura ca declarada parcial (no «sense regles»)",
          "parcials" in (r["aviso_cobertura"] or ""), r["aviso_cobertura"])
# Desactivat explícit: sense avís d'absència
os.environ["LDS_LANGUAGETOOL"] = "0"
correccion._CACHE_REVISION.clear()
r = correccion.revisar("Hi havien moltes persones.", idioma="ca")
comprobar("LT desactivat: estat declarat, sense avís d'absència",
          r["languagetool"]["motivo"] == "desactivado"
          and not any(a["codigo"] == "languagetool_no_disponible"
                      for a in r["avisos"]), r["languagetool"])
del os.environ["LDS_LANGUAGETOOL"]
del os.environ["LDS_LANGUAGETOOL_URL"]
correccion._LT_ESTADO_CACHE.update({"cuando": 0.0, "estado": None})
correccion._CACHE_REVISION.clear()

# ═══ 4. LLEGIBILITAT PER IDIOMA ═══════════════════════════════════════
print("== Llegibilitat ==")
SIL = {"es": {"río": 2, "día": 2, "teatro": 3, "poeta": 3, "caos": 2,
              "historia": 3, "ciudad": 2, "cuidado": 3, "aire": 2,
              "Europa": 3, "murciélago": 4, "guerra": 2, "león": 2,
              "país": 2},
       "ca": {"història": 4, "família": 4, "aigua": 2, "quatre": 2,
              "raïm": 2, "diari": 3, "ciutat": 2, "iogurt": 2,
              "guant": 1, "teatre": 3, "gràcia": 3, "llengua": 2,
              "feina": 2, "escola": 3},
       "en": {"cat": 1, "table": 2, "people": 2, "readability": 5,
              "beautiful": 3, "sentence": 2, "computer": 3,
              "university": 5, "strength": 1}}
for lang, casos in SIL.items():
    mal = [(p, legibilidad.silabas(p, lang), n)
           for p, n in casos.items()
           if legibilidad.silabas(p, lang) != n]
    comprobar("síl·labes %s %d/%d" % (lang, len(casos) - len(mal),
                                      len(casos)), not mal, mal)
FACIL = {
    "ca": "El gat dorm a la cadira. La nena mira el mar. El sol "
          "escalfa la sorra i el vent mou les fulles dels arbres "
          "del parc mentre les barques tornen al port.",
    "es": "El gato duerme en la silla. La niña mira el mar. El sol "
          "calienta la arena y el viento mueve las hojas de los "
          "árboles del parque mientras las barcas vuelven al puerto.",
    "en": "The cat sleeps on the chair. The girl looks at the sea. "
          "The sun warms the sand and the wind moves the leaves of "
          "the trees in the park while the boats come back to port.",
}
DIFICIL = {
    "ca": "La implementació de la normativa administrativa "
          "corresponent a la regulació de les activitats comercials "
          "extraordinàries requereix una interpretació sistemàtica "
          "de les disposicions reglamentàries vigents en matèria de "
          "procediment sancionador i de responsabilitat patrimonial.",
    "es": "La implementación de la normativa administrativa "
          "correspondiente a la regulación de las actividades "
          "comerciales extraordinarias requiere una interpretación "
          "sistemática de las disposiciones reglamentarias vigentes "
          "en materia de procedimiento sancionador y de "
          "responsabilidad patrimonial.",
    "en": "The implementation of the administrative regulations "
          "corresponding to the extraordinary commercial activities "
          "requires a systematic interpretation of the currently "
          "applicable regulatory provisions concerning sanctioning "
          "procedures and patrimonial liability.",
}
FORMULA_ESPERADA = {"ca": "szigriszt_pazos_adaptada_ca",
                    "es": "fernandez_huerta",
                    "en": "flesch_reading_ease"}
for lang in ("ca", "es", "en"):
    facil = legibilidad.legibilidad(FACIL[lang])
    dificil = legibilidad.legibilidad(DIFICIL[lang])
    print("    %s fàcil=%s difícil=%s fórmula=%s"
          % (lang, facil["indice"], dificil["indice"], facil["formula"]))
    comprobar("llegibilitat %s: fórmula pròpia amb etiqueta" % lang,
              facil["formula"] == FORMULA_ESPERADA[lang]
              and facil["idioma"] == lang
              and facil["formula_etiqueta"]["ca"]
              and facil["formula_etiqueta"]["es"]
              and facil["formula_etiqueta"]["en"], facil)
    comprobar("llegibilitat %s: fàcil > difícil" % lang,
              facil["indice"] > dificil["indice"],
              (facil["indice"], dificil["indice"]))
# Corpus variat: índexs reals impresos com a evidència, sense saturació total
indices = [legibilidad.legibilidad(t)["indice"] for t in CORPUS_CA]
print("    índexs corpus ca:", indices)
comprobar("corpus ca: índexs calculats i no tots saturats a 100",
          all(i is not None for i in indices)
          and any(i < 95 for i in indices), indices)
corto = legibilidad.legibilidad("El gat dorm.", idioma="ca")
comprobar("text curt: avís d'orientatiu", corto["aviso"] == "texto_corto",
          corto)
desconocido = legibilidad.legibilidad(
    "Bonjour le monde, ceci est un texte en français avec des "
    "phrases assez longues pour pouvoir compter les mots.")
comprobar("idioma no suportat: índex None, no s'inventa",
          desconocido["indice"] is None
          and desconocido["aviso"] == "idioma_no_soportado", desconocido)

# ═══ 5. TRADUCCIÓ: INTENT LOCAL REAL + AVALUADOR ══════════════════════
print("== Traducció ==")
MUESTRA_ES = ("La bibliotecaria guardó los 12 manuscritos en una caja "
              "de madera y le dijo a Marta que el archivo abriría el "
              "lunes a las nueve. Fuera llovía, pero el pueblo entero "
              "esperaba la fiesta de la cosecha.")
MUESTRA_CA_REF = ("La bibliotecària va guardar els 12 manuscrits en "
                  "una caixa de fusta i va dir a la Marta que l'arxiu "
                  "obriria dilluns a les nou. A fora plovia, però tot "
                  "el poble esperava la festa de la collita.")
MUESTRA_CA = MUESTRA_CA_REF
MUESTRA_ES_REF = MUESTRA_ES
for origen, destino, texto in (("es", "ca", MUESTRA_ES),
                               ("ca", "es", MUESTRA_CA)):
    r = traductor.traducir(texto, origen, destino,
                           motor_forzado="argos")
    print("    %s->%s argos: estado=%s motivo=%s"
          % (origen, destino, r.get("estado"),
             str(r.get("motivo"))[:160]))
    comprobar("traducció local %s->%s: resultat honest (sense xarxa)"
              % (origen, destino),
              r.get("estado") in ("completado", "fallo")
              and (r.get("traduccion") or r.get("motivo")), r)
# Avaluador: discrimina referència, degradada i pèrdua de dades
buena = evtrad.evaluar(MUESTRA_ES, MUESTRA_CA_REF,
                       referencia=MUESTRA_CA_REF,
                       retrotraduccion=MUESTRA_ES)
degradada = evtrad.evaluar(
    MUESTRA_ES, "La dona va posar uns papers en una caixa.",
    referencia=MUESTRA_CA_REF,
    retrotraduccion="La mujer puso unos papeles en una caja.")
print("    avaluador bona:", buena["chrf_referencia"],
      buena["f1_tokens_referencia"], buena["chrf_retrotraduccion"])
print("    avaluador degradada:", degradada["chrf_referencia"],
      degradada["f1_tokens_referencia"],
      degradada["chrf_retrotraduccion"])
comprobar("avaluador: referència perfecta chrF=1",
          buena["chrf_referencia"] == 1.0, buena)
comprobar("avaluador: degradada puntua molt més baix",
          degradada["chrf_referencia"] < buena["chrf_referencia"] - 0.3
          and degradada["chrf_retrotraduccion"]
          < buena["chrf_retrotraduccion"] - 0.3, degradada)
comprobar("avaluador: conservació detecta número i nom perduts",
          degradada["conservacion"]["numeros"]["faltan"] == ["12"]
          and "Marta" in
          degradada["conservacion"]["nombres_propios"]["faltan"],
          degradada["conservacion"])
comprobar("avaluador: conservació completa a la referència",
          buena["conservacion"]["numeros"]["presentes"] == 1
          and buena["conservacion"]["nombres_propios"]["presentes"] == 1,
          buena["conservacion"])

# ═══ 6. RECOMANACIONS: OPT-IN, ROTACIÓ, CORREU TANCAT ═════════════════
print("== Recomanacions ==")
est = rec.estado_inicial()
res, est = rec.recomendacion_para_usuario(est, fecha="2026-12-23",
                                          idioma="ca")
comprobar("opt-in pendent: llibre dins l'app, correu tancat",
          res["estado"] == "ok" and res["opt_in"] is None
          and res["opt_in_pendiente"]
          and res["envio_correo"]["estado"] == "no_enviado"
          and res["envio_correo"]["destinatario"] is None, res)
res2, est2 = rec.recomendacion_para_usuario(est, fecha="2026-12-25",
                                            idioma="ca")
comprobar("mateixa setmana: mateix llibre, historial intacte",
          res2["misma_semana"]
          and res2["recomendacion"]["id"] == res["recomendacion"]["id"]
          and est2 == est, (res2, est2))
# Rotació completa sense repetir
est = rec.actualizar_preferencias(rec.estado_inicial(),
                                  {"activo": True, "idioma": "ca"})
vistos = []
dia = date(2026, 12, 21)
for semana in range(21):
    res, est = rec.recomendacion_para_usuario(
        est, fecha=dia + timedelta(weeks=semana), idioma="ca")
    vistos.append(res["recomendacion"]["id"])
comprobar("rotació 21 setmanes sense repetir (catàleg sencer)",
          len(set(vistos)) == 21, vistos)
# Opt-out
est = rec.actualizar_preferencias(est, {"activo": False,
                                        "correo_consentimiento": True})
comprobar("opt-out apaga també el consentiment de correu",
          est["activo"] is False and not est["correo_consentimiento"],
          est)
res, _ = rec.recomendacion_para_usuario(est, fecha="2027-01-04")
comprobar("opt-out: sense llibre", res["estado"] == "opt_out"
          and res["recomendacion"] is None, res)
# Consentiment de correu sense opt-in no s'accepta
est = rec.actualizar_preferencias(rec.estado_inicial(),
                                  {"correo_consentimiento": True})
comprobar("consentiment de correu exigeix opt-in previ",
          not est["correo_consentimiento"], est)
# Porta de correu: les 8 combinacions
res_ok, _ = rec.recomendacion_para_usuario(
    rec.actualizar_preferencias(rec.estado_inicial(), {"activo": True}),
    fecha="2026-12-23", idioma="ca")
combinaciones = []
for activado in (False, True):
    for consentimiento in (False, True):
        for destinatario in (False, True):
            envio = rec.preparar_envio_correo(
                res_ok, consentimiento=consentimiento,
                destinatario_confirmado=destinatario,
                activado_global=activado)
            combinaciones.append(envio["estado"])
comprobar("porta correu: només 1/8 combinacions queda llesta "
          "(i no s'envia des d'aquí)",
          combinaciones.count("listo_para_enviar") == 1
          and combinaciones.count("no_enviado") == 7, combinaciones)
# Cap import de xarxa/correu al mòdul
fuente = open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "recomendaciones.py"),
              encoding="utf-8").read()
comprobar("recomendaciones.py sense imports de xarxa/correu",
          all(x not in fuente for x in
              ("import smtplib", "import urllib", "import socket",
               "requests")))

# ═══ 7. RUTES DE L'APP ═══════════════════════════════════════════════
print("== Rutes app ==")
import app as app_mod      # noqa: E402
import auth as lds_auth    # noqa: E402
app_mod.app.config["TESTING"] = True
pw = "Autenticacion1!"
lds_auth.crear_usuario("ana", pw, "free", email="ana@example.com")
lds_auth.crear_usuario("luis", pw, "free", email="luis@example.com")


def cliente(u):
    c = app_mod.app.test_client()
    r = c.post("/api/auth/login", json={"usuario": u, "contrasena": pw})
    assert r.status_code == 200, r.data
    return c


ana, luis, anon = cliente("ana"), cliente("luis"), app_mod.app.test_client()
r = anon.get("/api/recomendacion-semanal")
comprobar("ruta reco sense sessió 401", r.status_code == 401)
r = ana.get("/api/recomendacion-semanal?idioma=ca")
d = r.get_json() or {}
comprobar("ruta reco: llibre + correu activat nomes opt-in",
          d.get("ok") and d["recomendacion"]["recomendacion"]
          and d["preferencias"]["correo_activado"] is True
          and d["recomendacion"]["envio_correo"]["estado"]
          == "no_enviado", str(d)[:300])
id_ana = d["recomendacion"]["recomendacion"]["id"]
r = ana.get("/api/recomendacion-semanal?idioma=ca")
d = r.get_json() or {}
comprobar("ruta reco: recarregar torna el mateix llibre",
          d["recomendacion"]["recomendacion"]["id"] == id_ana
          and d["recomendacion"]["misma_semana"], str(d)[:200])
r = ana.post("/api/recomendacion-semanal/preferencias",
             json={"activo": False})
comprobar("ruta preferències opt-out desat",
          (r.get_json() or {}).get("preferencias", {}).get("activo")
          is False, r.data[:200])
r = ana.get("/api/recomendacion-semanal?idioma=ca")
d = r.get_json() or {}
comprobar("ruta reco amb opt-out: sense llibre",
          d["recomendacion"]["estado"] == "opt_out"
          and d["recomendacion"]["recomendacion"] is None, str(d)[:200])
r = luis.get("/api/recomendacion-semanal?idioma=es")
d = r.get_json() or {}
comprobar("aïllament: l'opt-out de l'ana no afecta en luis",
          d["recomendacion"]["estado"] == "ok", str(d)[:200])
r = ana.post("/api/recomendacion-semanal/preferencias",
             json={"activo": True, "correo_consentimiento": True})
d = r.get_json() or {}
comprobar("opt-in + consentiment desats, correu activat opt-in",
          d["preferencias"]["activo"] is True
          and d["preferencias"]["correo_consentimiento"] is True
          and d["preferencias"]["correo_activado"] is True, d)

print("\n%d OK · %d fallades" % (len(OK), len(FALLOS)))
sys.exit(1 if FALLOS else 0)
