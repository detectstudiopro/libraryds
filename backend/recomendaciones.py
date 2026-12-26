#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Recomanacions setmanals de llibres per a LibraryDS (local, preparat).

Idea d'Albert: si l'anàlisi captiva, la gent voldrà llegir el llibre.
Cada setmana, un clàssic de domini públic (ca/es/en) amb un «ganxo
d'anàlisi»: per què captiva, tema, recurs/idea clau i una pregunta per
pensar — com el comentari de text de ``analisis_texto.py``, però en
miniatura i abans de llegir, no després.

Regles de veritat i de seguretat:

* Només metadades i ganxo redactat aquí. Cap text complet de cap llibre.
* Cap cita: el camp ``cita`` és sempre ``None``. No s'inventen cites ni
  se'n reprodueixen de dubtoses; si algun dia n'hi ha, hauran de ser
  famoses i verificables contra l'edició de domini públic.
* L'extensió és aproximada i es marca com a tal (``extension_aprox``).
* La font legal s'indica com a tipus (domini públic; on cercar-lo), sense
  enllaç concret: els enllaços s'han de verificar un per un abans
  d'integrar-ho, no s'inventen URL.
* Determinista: mateixa setmana ISO + mateix perfil + mateix historial
  = mateixa recomanació, sense aleatorietat ni xarxa.
* Rotació sense repetir fins a exhaurir el catàleg filtrat: les setmanes
  consecutives recorren una permutació determinista del catàleg; només
  quan s'exhaureix comença un cicle nou. La garantia completa és amb
  l'historial desat (el que farà la integració); sense historial, la
  garantia és dins de cada bloc de cicle i mai dues setmanes seguides
  el mateix llibre.
* Opt-in/opt-out explícit: amb opt-out no hi ha recomanació.
* Enviament només com a contracte: ``preparar_envio`` retorna el text
  preparat amb ``estado: no_enviado``. Aquí no s'envia res, no hi ha cap
  adreça i no es fa cap crida de xarxa. Activar enviaments reals és una
  decisió d'Albert (vegeu docs/2026-12-23-RECOMANACIONS-SETMANALS.md).
* Segona onada (2026-12-23): mecanisme dins l'app amb opt-in persistent
  per usuari (``recomendacion_para_usuario``: estat serialitzable,
  rotació amb historial que no avança en recarregar la mateixa setmana)
  i correu preparat però DESACTIVAT per defecte
  (``preparar_envio_correo``: sense activació global + consentiment +
  destinatari confirmat, no hi ha ni tan sols text llest per enviar;
  i amb tot això, aquest mòdul continua sense enviar res).
"""

import argparse
import copy
import hashlib
import json
import unicodedata
from datetime import date, datetime, timedelta

IDIOMAS_SOPORTADOS = ("ca", "es", "en")
CANALES_ENVIO = ("correo", "notificacion")

# Etiquetes canòniques -> nom en cada idioma. Les claus són internes;
# el perfil de l'usuari pot fer servir el nom en qualsevol dels tres.
GENEROS = {
    "novela": {"ca": "novel·la", "es": "novela", "en": "novel"},
    "novela_corta": {"ca": "novel·la curta", "es": "novela corta",
                     "en": "novella"},
    "aventura": {"ca": "aventura", "es": "aventura", "en": "adventure"},
    "misterio": {"ca": "misteri", "es": "misterio", "en": "mystery"},
    "terror": {"ca": "terror", "es": "terror", "en": "horror"},
    "ciencia_ficcion": {"ca": "ciència-ficció", "es": "ciencia ficción",
                        "en": "science fiction"},
    "fantasia": {"ca": "fantasia", "es": "fantasía", "en": "fantasy"},
    "poesia": {"ca": "poesia", "es": "poesía", "en": "poetry"},
    "teatro": {"ca": "teatre", "es": "teatro", "en": "theatre"},
    "cuento": {"ca": "conte", "es": "cuento", "en": "short story"},
    "satira": {"ca": "sàtira", "es": "sátira", "en": "satire"},
}

TEMAS = {
    "amor": {"ca": "amor", "es": "amor", "en": "love"},
    "muerte": {"ca": "mort", "es": "muerte", "en": "death"},
    "identidad": {"ca": "identitat", "es": "identidad", "en": "identity"},
    "libertad": {"ca": "llibertat", "es": "libertad", "en": "freedom"},
    "ambicion": {"ca": "ambició", "es": "ambición", "en": "ambition"},
    "locura": {"ca": "bogeria", "es": "locura", "en": "madness"},
    "justicia": {"ca": "justícia", "es": "justicia", "en": "justice"},
    "poder": {"ca": "poder", "es": "poder", "en": "power"},
    "infancia": {"ca": "infantesa", "es": "infancia", "en": "childhood"},
    "viaje": {"ca": "viatge", "es": "viaje", "en": "journey"},
    "sociedad": {"ca": "societat", "es": "sociedad", "en": "society"},
    "miedo": {"ca": "por", "es": "miedo", "en": "fear"},
    "destino": {"ca": "destí", "es": "destino", "en": "fate"},
    "naturaleza": {"ca": "natura", "es": "naturaleza", "en": "nature"},
    "dinero": {"ca": "diners", "es": "dinero", "en": "money"},
    "supervivencia": {"ca": "supervivència", "es": "supervivencia",
                      "en": "survival"},
}


def _libro(id_, titulo, autor, idioma, ano, generos, temas, palabras,
           donde_buscar, gancho):
    """gancho: {ca/es/en: (per_que_captiva, idea_clau, pregunta)}."""
    return {
        "id": id_,
        "titulo": titulo,
        "autor": autor,
        "idioma_original": idioma,
        "ano_publicacion": ano,
        "generos": list(generos),
        "temas": list(temas),
        "extension_aprox": {
            "palabras_aprox": palabras,
            "aproximada": True,
            "nivel": ("breve" if palabras < 40000 else
                      "media" if palabras < 150000 else "larga"),
        },
        "fuente_legal": {
            "tipo": "dominio_publico",
            "donde_buscar": list(donde_buscar),
            "enlace": None,  # pendent de verificació un per un; no inventar
        },
        "gancho": {
            lang: {"por_que_captiva": g[0], "recurso_o_idea_clave": g[1],
                   "pregunta_para_pensar": g[2]}
            for lang, g in gancho.items()
        },
    }


_GUT = ("Project Gutenberg",)
_VIQ = ("Viquitexts", "Project Gutenberg")
_CER = ("Biblioteca Virtual Miguel de Cervantes", "Project Gutenberg")

# Catàleg local: clàssics de domini públic en català, castellà i anglès.
# Autors morts fa molt més de 80 anys; cap obra amb drets vigents.
CATALOGO = (
    # ---------------- Català ----------------
    _libro(
        "tirant-lo-blanc", "Tirant lo Blanc", "Joanot Martorell", "ca",
        1490, ("novela", "aventura"), ("amor", "viaje", "poder"), 290000,
        _VIQ,
        {
            "ca": ("Un cavaller que guanya batalles amb estratègia i "
                   "enamora amb vergonya: l'heroi medieval més humà.",
                   "La ironia: l'èpica conviu amb l'humor i la vida "
                   "quotidiana de la cort.",
                   "Què fa més heroi, la força o saber esperar el moment?"),
            "es": ("Un caballero que gana batallas con estrategia y se "
                   "enamora con timidez: el héroe medieval más humano.",
                   "La ironía: la épica convive con el humor y la vida "
                   "cotidiana de la corte.",
                   "¿Qué hace más héroe, la fuerza o saber esperar el "
                   "momento?"),
            "en": ("A knight who wins battles by strategy and falls in "
                   "love shyly: the most human medieval hero.",
                   "Irony: epic deeds sit beside humour and everyday "
                   "court life.",
                   "What makes a hero more: strength, or knowing when "
                   "to wait?"),
        }),
    _libro(
        "canigo", "Canigó", "Jacint Verdaguer", "ca", 1886,
        ("poesia", "aventura"), ("naturaleza", "destino", "amor"), 30000,
        _VIQ,
        {
            "ca": ("El Pirineu esdevé personatge: fades, monestirs i un "
                   "jove cavaller entre l'amor i la missió.",
                   "La personificació del paisatge: la muntanya sent, "
                   "parla i jutja.",
                   "Pot un paisatge explicar qui som millor que una "
                   "biografia?"),
            "es": ("El Pirineo se convierte en personaje: hadas, "
                   "monasterios y un joven caballero entre el amor y "
                   "la misión.",
                   "La personificación del paisaje: la montaña siente, "
                   "habla y juzga.",
                   "¿Puede un paisaje explicar quiénes somos mejor que "
                   "una biografía?"),
            "en": ("The Pyrenees become a character: fairies, "
                   "monasteries and a young knight torn between love "
                   "and mission.",
                   "Personification of landscape: the mountain feels, "
                   "speaks and judges.",
                   "Can a landscape explain who we are better than a "
                   "biography?"),
        }),
    _libro(
        "la-febre-dor", "La febre d'or", "Narcís Oller", "ca", 1890,
        ("novela",), ("dinero", "ambicion", "sociedad"), 180000, _VIQ,
        {
            "ca": ("Barcelona especula a la borsa i una família puja i "
                   "cau amb el preu de les accions.",
                   "El diner com a força que mou tots els personatges, "
                   "com un personatge més.",
                   "Quan el diner arriba de cop, què es trenca primer: "
                   "la família o la consciència?"),
            "es": ("Barcelona especula en bolsa y una familia sube y "
                   "cae con el precio de las acciones.",
                   "El dinero como fuerza que mueve a todos los "
                   "personajes, como un personaje más.",
                   "Cuando el dinero llega de golpe, ¿qué se rompe "
                   "antes: la familia o la conciencia?"),
            "en": ("Barcelona speculates on the stock market and a "
                   "family rises and falls with the share price.",
                   "Money as a force moving every character, like a "
                   "character itself.",
                   "When money arrives suddenly, what breaks first: "
                   "the family or the conscience?"),
        }),
    _libro(
        "la-bogeria", "La bogeria", "Narcís Oller", "ca", 1899,
        ("novela_corta",), ("locura", "sociedad", "identidad"), 35000,
        _VIQ,
        {
            "ca": ("Un home excèntric, uns amics que el miren i una "
                   "pregunta incòmoda: qui decideix què és normal?",
                   "El punt de vista dels altres: coneixem el protagonista "
                   "només per com el jutgen.",
                   "Si tothom et mira com un boig, acabes sentint-te'n?"),
            "es": ("Un hombre excéntrico, unos amigos que lo miran y "
                   "una pregunta incómoda: ¿quién decide qué es normal?",
                   "El punto de vista de los demás: conocemos al "
                   "protagonista solo por cómo lo juzgan.",
                   "Si todos te miran como a un loco, ¿acabas "
                   "sintiéndote uno?"),
            "en": ("An eccentric man, friends who watch him, and an "
                   "uncomfortable question: who decides what is normal?",
                   "Other people's viewpoint: we know the hero only "
                   "through how they judge him.",
                   "If everyone looks at you as mad, do you end up "
                   "feeling mad?"),
        }),
    _libro(
        "lauca-del-senyor-esteve", "L'auca del senyor Esteve",
        "Santiago Rusiñol", "ca", 1907, ("novela", "satira"),
        ("sociedad", "dinero", "identidad"), 45000, _VIQ,
        {
            "ca": ("Una botiga, tres generacions i un fill que vol ser "
                   "artista: el xoc entre el negoci i l'art.",
                   "La sàtira tendra: es riu de la botiga sense deixar "
                   "d'estimar-la.",
                   "Es pot heretar un negoci sense heretar també una "
                   "manera de viure?"),
            "es": ("Una tienda, tres generaciones y un hijo que quiere "
                   "ser artista: el choque entre el negocio y el arte.",
                   "La sátira tierna: se ríe de la tienda sin dejar de "
                   "quererla.",
                   "¿Se puede heredar un negocio sin heredar también "
                   "una manera de vivir?"),
            "en": ("A shop, three generations and a son who wants to "
                   "be an artist: business clashes with art.",
                   "Gentle satire: it laughs at the shop without "
                   "stopping loving it.",
                   "Can you inherit a business without also inheriting "
                   "a way of life?"),
        }),
    _libro(
        "mar-i-cel", "Mar i cel", "Àngel Guimerà", "ca", 1888,
        ("teatro",), ("amor", "identidad", "muerte"), 18000, _VIQ,
        {
            "ca": ("Un pirata i una captiva s'enamoren en un vaixell "
                   "on ningú no pot baixar: amor contra tot el món.",
                   "El vaixell com a escenari tancat que ho concentra "
                   "tot: honor, fe i desig.",
                   "L'amor pot néixer entre enemics sense trair ningú?"),
            "es": ("Un pirata y una cautiva se enamoran en un barco "
                   "del que nadie puede bajar: amor contra todo el "
                   "mundo.",
                   "El barco como escenario cerrado que lo concentra "
                   "todo: honor, fe y deseo.",
                   "¿Puede nacer el amor entre enemigos sin traicionar "
                   "a nadie?"),
            "en": ("A pirate and a captive fall in love aboard a ship "
                   "nobody can leave: love against the whole world.",
                   "The ship as a closed stage concentrating honour, "
                   "faith and desire.",
                   "Can love be born between enemies without betraying "
                   "anyone?"),
        }),
    # ---------------- Castellà ----------------
    _libro(
        "don-quijote", "Don Quijote de la Mancha",
        "Miguel de Cervantes", "es", 1605, ("novela", "satira"),
        ("locura", "identidad", "viaje"), 380000, _CER,
        {
            "ca": ("Un home que ha llegit massa vol viure com als "
                   "llibres, i el món li respon a cops de realitat.",
                   "El diàleg entre l'ideal (Quixot) i el sentit comú "
                   "(Sancho): dues veritats que es necessiten.",
                   "És millor viure una mentida noble o una veritat "
                   "gris?"),
            "es": ("Un hombre que ha leído demasiado quiere vivir como "
                   "en los libros, y el mundo le responde a golpes de "
                   "realidad.",
                   "El diálogo entre el ideal (Quijote) y el sentido "
                   "común (Sancho): dos verdades que se necesitan.",
                   "¿Es mejor vivir una mentira noble o una verdad "
                   "gris?"),
            "en": ("A man who has read too much wants to live as in "
                   "books, and the world answers with blows of reality.",
                   "The dialogue between the ideal (Quixote) and common "
                   "sense (Sancho): two truths that need each other.",
                   "Is it better to live a noble lie or a grey truth?"),
        }),
    _libro(
        "lazarillo-de-tormes", "La vida de Lazarillo de Tormes",
        "Anónimo", "es", 1554, ("novela", "satira"),
        ("supervivencia", "sociedad", "dinero"), 22000, _CER,
        {
            "ca": ("Un nen pobre aprèn a sobreviure amo rere amo, i "
                   "cada amo li ensenya una veritat incòmoda.",
                   "La picaresca: la fam com a escola i la ironia com a "
                   "arma dels febles.",
                   "Quant de la nostra moral depèn de tenir la panxa "
                   "plena?"),
            "es": ("Un niño pobre aprende a sobrevivir amo tras amo, y "
                   "cada amo le enseña una verdad incómoda.",
                   "La picaresca: el hambre como escuela y la ironía "
                   "como arma de los débiles.",
                   "¿Cuánto de nuestra moral depende de tener el "
                   "estómago lleno?"),
            "en": ("A poor boy learns to survive master after master, "
                   "and each master teaches him an uncomfortable truth.",
                   "The picaresque: hunger as a school and irony as "
                   "the weapon of the weak.",
                   "How much of our morality depends on a full "
                   "stomach?"),
        }),
    _libro(
        "la-vida-es-sueno", "La vida es sueño",
        "Pedro Calderón de la Barca", "es", 1635, ("teatro",),
        ("libertad", "destino", "identidad"), 18000, _CER,
        {
            "ca": ("Un príncep tancat des de nen desperta a palau i no "
                   "sap si viu o somia.",
                   "La metàfora del somni: si tot pot ser somni, com hem "
                   "d'actuar desperts?",
                   "Som lliures o només representem un paper escrit "
                   "per altres?"),
            "es": ("Un príncipe encerrado desde niño despierta en "
                   "palacio y no sabe si vive o sueña.",
                   "La metáfora del sueño: si todo puede ser sueño, "
                   "¿cómo debemos actuar despiertos?",
                   "¿Somos libres o solo representamos un papel "
                   "escrito por otros?"),
            "en": ("A prince locked away since childhood wakes in a "
                   "palace unsure whether he lives or dreams.",
                   "The dream metaphor: if everything may be a dream, "
                   "how should we act awake?",
                   "Are we free, or only playing a part written by "
                   "others?"),
        }),
    _libro(
        "rimas-y-leyendas", "Rimas y leyendas",
        "Gustavo Adolfo Bécquer", "es", 1871, ("poesia", "cuento"),
        ("amor", "muerte", "miedo"), 45000, _CER,
        {
            "ca": ("Poemes breus com sospirs i llegendes de fantasmes: "
                   "l'amor que arriba tard i la mort que no espera.",
                   "La brevetat: dir molt amb molt poques paraules, com "
                   "una nota que encara sona.",
                   "Per què les coses no dites pesen més que les dites?"),
            "es": ("Poemas breves como suspiros y leyendas de "
                   "fantasmas: el amor que llega tarde y la muerte que "
                   "no espera.",
                   "La brevedad: decir mucho con muy pocas palabras, "
                   "como una nota que aún suena.",
                   "¿Por qué lo no dicho pesa más que lo dicho?"),
            "en": ("Poems brief as sighs and legends of ghosts: love "
                   "that arrives late and death that does not wait.",
                   "Brevity: saying much with very few words, like a "
                   "note still sounding.",
                   "Why does the unsaid weigh more than the said?"),
        }),
    _libro(
        "la-regenta", "La Regenta", "Leopoldo Alas (Clarín)", "es",
        1885, ("novela",), ("sociedad", "amor", "ambicion"), 320000,
        _CER,
        {
            "ca": ("Una ciutat petita que ho mira tot i una dona "
                   "atrapada entre el desig i la mirada dels altres.",
                   "El narrador que entra en tots els caps: ningú no "
                   "queda sense retrat.",
                   "Qui jutja més, la societat o nosaltres mateixos?"),
            "es": ("Una ciudad pequeña que lo mira todo y una mujer "
                   "atrapada entre el deseo y la mirada de los demás.",
                   "El narrador que entra en todas las cabezas: nadie "
                   "queda sin retrato.",
                   "¿Quién juzga más, la sociedad o nosotros mismos?"),
            "en": ("A small city that watches everything and a woman "
                   "trapped between desire and other people's gaze.",
                   "A narrator who enters every head: nobody escapes "
                   "portraiture.",
                   "Who judges more: society, or ourselves?"),
        }),
    _libro(
        "fortunata-y-jacinta", "Fortunata y Jacinta",
        "Benito Pérez Galdós", "es", 1887, ("novela",),
        ("amor", "sociedad", "dinero"), 340000, _CER,
        {
            "ca": ("Dues dones, un mateix home i tot Madrid al mig: "
                   "l'amor contra les classes socials.",
                   "El realisme total: la ciutat sencera respira dins "
                   "la novel·la.",
                   "Pot l'amor saltar-se les normes que la societat "
                   "imposa?"),
            "es": ("Dos mujeres, un mismo hombre y todo Madrid en "
                   "medio: el amor contra las clases sociales.",
                   "El realismo total: la ciudad entera respira dentro "
                   "de la novela.",
                   "¿Puede el amor saltarse las normas que impone la "
                   "sociedad?"),
            "en": ("Two women, one man and all Madrid between them: "
                   "love against social class.",
                   "Total realism: the whole city breathes inside the "
                   "novel.",
                   "Can love break the rules society imposes?"),
        }),
    _libro(
        "niebla", "Niebla", "Miguel de Unamuno", "es", 1914,
        ("novela",), ("identidad", "destino", "muerte"), 55000, _CER,
        {
            "ca": ("El protagonista visita l'autor per protestar "
                   "perquè no vol morir: ficció contra realitat.",
                   "La metaficció: el personatge discuteix amb qui "
                   "l'ha creat.",
                   "Si algú escrivís la teva vida, què li demanaries?"),
            "es": ("El protagonista visita al autor para protestar "
                   "porque no quiere morir: ficción contra realidad.",
                   "La metaficción: el personaje discute con quien lo "
                   "ha creado.",
                   "Si alguien escribiera tu vida, ¿qué le pedirías?"),
            "en": ("The hero visits the author to protest that he "
                   "does not want to die: fiction against reality.",
                   "Metafiction: the character argues with his "
                   "creator.",
                   "If someone were writing your life, what would you "
                   "ask them?"),
        }),
    # ---------------- Anglès ----------------
    _libro(
        "pride-and-prejudice", "Pride and Prejudice", "Jane Austen",
        "en", 1813, ("novela", "satira"), ("amor", "sociedad", "dinero"),
        122000, _GUT,
        {
            "ca": ("Dues persones que es jutgen malament des del "
                   "primer dia i han d'aprendre a mirar-se de nou.",
                   "La ironia fina: cada frase educada amaga una "
                   "estocada.",
                   "Quant de temps triguem a admetre que ens hem "
                   "equivocat amb algú?"),
            "es": ("Dos personas que se juzgan mal desde el primer "
                   "día y deben aprender a mirarse de nuevo.",
                   "La ironía fina: cada frase educada esconde una "
                   "estocada.",
                   "¿Cuánto tardamos en admitir que nos hemos "
                   "equivocado con alguien?"),
            "en": ("Two people who misjudge each other from day one "
                   "and must learn to see each other anew.",
                   "Fine irony: every polite sentence hides a thrust.",
                   "How long do we take to admit we were wrong about "
                   "someone?"),
        }),
    _libro(
        "frankenstein", "Frankenstein", "Mary Shelley", "en", 1818,
        ("terror", "ciencia_ficcion"), ("ambicion", "identidad", "miedo"),
        75000, _GUT,
        {
            "ca": ("Un científic crea vida i després abandona la seva "
                   "criatura: qui és el monstre de debò?",
                   "El relat dins el relat: escoltem el creador i també "
                   "la criatura.",
                   "Som responsables del que creem, encara que ens "
                   "faci por?"),
            "es": ("Un científico crea vida y luego abandona a su "
                   "criatura: ¿quién es el monstruo de verdad?",
                   "El relato dentro del relato: escuchamos al creador "
                   "y también a la criatura.",
                   "¿Somos responsables de lo que creamos, aunque nos "
                   "dé miedo?"),
            "en": ("A scientist creates life and then abandons his "
                   "creature: who is the real monster?",
                   "A story within a story: we hear the creator and "
                   "also the creature.",
                   "Are we responsible for what we create, even if "
                   "it frightens us?"),
        }),
    _libro(
        "jane-eyre", "Jane Eyre", "Charlotte Brontë", "en", 1847,
        ("novela",), ("amor", "libertad", "identidad"), 185000, _GUT,
        {
            "ca": ("Una noia sense diners ni família que no accepta "
                   "viure de genolls: ni per amor.",
                   "La veu en primera persona: Jane ens parla com a "
                   "iguals, sense demanar permís.",
                   "Què no vendries mai, ni per amor ni per seguretat?"),
            "es": ("Una chica sin dinero ni familia que no acepta "
                   "vivir de rodillas: ni por amor.",
                   "La voz en primera persona: Jane nos habla como a "
                   "iguales, sin pedir permiso.",
                   "¿Qué no venderías nunca, ni por amor ni por "
                   "seguridad?"),
            "en": ("A girl with no money and no family who refuses to "
                   "live on her knees: not even for love.",
                   "The first-person voice: Jane speaks to us as "
                   "equals, without asking permission.",
                   "What would you never sell, not for love or "
                   "safety?"),
        }),
    _libro(
        "moby-dick", "Moby-Dick", "Herman Melville", "en", 1851,
        ("aventura", "novela"), ("ambicion", "naturaleza", "destino"),
        209000, _GUT,
        {
            "ca": ("Un capità obsessionat amb una balena blanca "
                   "arrossega tot el vaixell cap a la seva venjança.",
                   "La balena com a símbol obert: cada lector hi veu "
                   "una cosa diferent.",
                   "Quan una obsessió deixa de ser força i esdevé "
                   "condemna?"),
            "es": ("Un capitán obsesionado con una ballena blanca "
                   "arrastra a todo el barco hacia su venganza.",
                   "La ballena como símbolo abierto: cada lector ve "
                   "en ella algo distinto.",
                   "¿Cuándo una obsesión deja de ser fuerza y se "
                   "vuelve condena?"),
            "en": ("A captain obsessed with a white whale drags his "
                   "whole ship towards his revenge.",
                   "The whale as an open symbol: every reader sees "
                   "something different in it.",
                   "When does an obsession stop being strength and "
                   "become a sentence?"),
        }),
    _libro(
        "alice-in-wonderland", "Alice's Adventures in Wonderland",
        "Lewis Carroll", "en", 1865, ("cuento", "fantasia"),
        ("infancia", "identidad", "locura"), 26000, _GUT,
        {
            "ca": ("Una nena cau en un món on la lògica juga a "
                   "l'inrevés i els adults són els estranys.",
                   "El joc de paraules: el llenguatge mateix és "
                   "l'aventura.",
                   "I si les normes que obeïm fossin tan absurdes com "
                   "les del País de les Meravelles?"),
            "es": ("Una niña cae en un mundo donde la lógica juega al "
                   "revés y los adultos son los extraños.",
                   "El juego de palabras: el lenguaje mismo es la "
                   "aventura.",
                   "¿Y si las normas que obedecemos fueran tan "
                   "absurdas como las del País de las Maravillas?"),
            "en": ("A girl falls into a world where logic plays "
                   "backwards and the adults are the strange ones.",
                   "Wordplay: language itself is the adventure.",
                   "What if the rules we obey were as absurd as "
                   "Wonderland's?"),
        }),
    _libro(
        "sherlock-holmes", "The Adventures of Sherlock Holmes",
        "Arthur Conan Doyle", "en", 1892, ("misterio", "cuento"),
        ("justicia", "sociedad"), 105000, _GUT,
        {
            "ca": ("Dotze casos on els detalls petits — fang, cendra, "
                   "una mirada — ho expliquen tot.",
                   "La deducció com a espectacle: Holmes llegeix les "
                   "persones com un text.",
                   "Què diuen de tu els detalls que no controles?"),
            "es": ("Doce casos donde los detalles pequeños — barro, "
                   "ceniza, una mirada — lo explican todo.",
                   "La deducción como espectáculo: Holmes lee a las "
                   "personas como un texto.",
                   "¿Qué dicen de ti los detalles que no controlas?"),
            "en": ("Twelve cases where small details — mud, ash, a "
                   "glance — explain everything.",
                   "Deduction as spectacle: Holmes reads people like "
                   "a text.",
                   "What do the details you do not control say about "
                   "you?"),
        }),
    _libro(
        "dorian-gray", "The Picture of Dorian Gray", "Oscar Wilde",
        "en", 1890, ("novela",), ("ambicion", "identidad", "muerte"),
        78000, _GUT,
        {
            "ca": ("Un jove ven l'ànima per no envellir mai, i el seu "
                   "retrat paga el preu per ell.",
                   "El retrat com a mirall moral: la bellesa per fora, "
                   "la corrupció per dins.",
                   "Si ningú no veiés les conseqüències, com viuries?"),
            "es": ("Un joven vende su alma por no envejecer nunca, y "
                   "su retrato paga el precio por él.",
                   "El retrato como espejo moral: la belleza por "
                   "fuera, la corrupción por dentro.",
                   "Si nadie viera las consecuencias, ¿cómo vivirías?"),
            "en": ("A young man sells his soul never to age, and his "
                   "portrait pays the price for him.",
                   "The portrait as a moral mirror: beauty outside, "
                   "corruption inside.",
                   "If nobody saw the consequences, how would you "
                   "live?"),
        }),
    _libro(
        "dracula", "Dracula", "Bram Stoker", "en", 1897,
        ("terror", "novela"), ("miedo", "viaje", "muerte"), 160000,
        _GUT,
        {
            "ca": ("Cartes, diaris i telegrames reconstrueixen un "
                   "monstre que mai no narra: el terror s'acosta "
                   "paper a paper.",
                   "La novel·la epistolar: la veritat arriba a trossos, "
                   "com a la vida real.",
                   "Per què ens fa més por allò que només entreveiem?"),
            "es": ("Cartas, diarios y telegramas reconstruyen a un "
                   "monstruo que nunca narra: el terror se acerca "
                   "papel a papel.",
                   "La novela epistolar: la verdad llega a trozos, "
                   "como en la vida real.",
                   "¿Por qué nos da más miedo lo que solo "
                   "entreveemos?"),
            "en": ("Letters, diaries and telegrams rebuild a monster "
                   "who never narrates: terror approaches paper by "
                   "paper.",
                   "The epistolary novel: truth arrives in pieces, as "
                   "in real life.",
                   "Why does what we only glimpse frighten us more?"),
        }),
)


# ----------------------------------------------------------------------
# Utilitats
# ----------------------------------------------------------------------
def _norm(texto):
    s = unicodedata.normalize("NFKD", str(texto or "").strip().lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    return s.replace("·", "").replace("-", "_").replace(" ", "_")


def _indice_alias(tabla):
    """Nom en qualsevol idioma (o clau) -> clau canònica."""
    indice = {}
    for clave, nombres in tabla.items():
        indice[_norm(clave)] = clave
        for nombre in nombres.values():
            indice[_norm(nombre)] = clave
    return indice


_ALIAS_GENEROS = _indice_alias(GENEROS)
_ALIAS_TEMAS = _indice_alias(TEMAS)


def catalogo():
    """Còpia profunda del catàleg (el de dins no es pot tocar)."""
    return copy.deepcopy(list(CATALOGO))


def validar_catalogo(libros=None):
    """Retorna la llista d'errors del catàleg (buida si tot és correcte)."""
    errores = []
    vistos = set()
    for libro in (CATALOGO if libros is None else libros):
        lid = libro.get("id")
        if not lid or lid in vistos:
            errores.append("id buit o repetit: %r" % (lid,))
        vistos.add(lid)
        if libro.get("idioma_original") not in IDIOMAS_SOPORTADOS:
            errores.append("%s: idioma no suportat" % lid)
        for genero in libro.get("generos", []):
            if genero not in GENEROS:
                errores.append("%s: gènere desconegut %r" % (lid, genero))
        for tema in libro.get("temas", []):
            if tema not in TEMAS:
                errores.append("%s: tema desconegut %r" % (lid, tema))
        for lang in IDIOMAS_SOPORTADOS:
            gancho = libro.get("gancho", {}).get(lang, {})
            for campo in ("por_que_captiva", "recurso_o_idea_clave",
                          "pregunta_para_pensar"):
                if not str(gancho.get(campo, "")).strip():
                    errores.append("%s: ganxo %s/%s buit"
                                   % (lid, lang, campo))
        if libro.get("fuente_legal", {}).get("tipo") != "dominio_publico":
            errores.append("%s: font legal no és domini públic" % lid)
    return errores


def _validar_idioma(idioma):
    idioma = str(idioma or "ca").strip().lower()
    if idioma not in IDIOMAS_SOPORTADOS:
        raise ValueError("idioma no suportat: %r (ca/es/en)" % (idioma,))
    return idioma


def normalizar_perfil(perfil=None):
    """Perfil de gustos -> forma canònica, amb avisos del no reconegut.

    Accepta claus en ca/es/en: generos/generes/genres, temas/temes/themes,
    idiomas/idiomes/languages, idioma/idioma_recomendacion/language i
    activo/opt_in (True) o opt_out (True = no vol recomanacions).
    Els valors de gènere/tema poden ser la clau interna o el nom en
    qualsevol dels tres idiomes. El que no es reconeix no filtra: es
    retorna a ``no_reconocidos`` perquè qui crida ho pugui mostrar.
    """
    perfil = dict(perfil or {})

    def _primero(*claves):
        for clave in claves:
            if clave in perfil and perfil[clave] is not None:
                return perfil[clave]
        return None

    def _lista(valor):
        if valor is None:
            return []
        if isinstance(valor, str):
            return [v for v in valor.replace(";", ",").split(",")
                    if v.strip()]
        return list(valor)

    no_reconocidos = []

    def _canonicos(valores, alias):
        salida = []
        for valor in _lista(valores):
            clave = alias.get(_norm(valor))
            if clave is None:
                no_reconocidos.append(str(valor))
            elif clave not in salida:
                salida.append(clave)
        return sorted(salida)

    idiomas = []
    for valor in _lista(_primero("idiomas", "idiomes", "languages")):
        codigo = str(valor).strip().lower()
        if codigo in IDIOMAS_SOPORTADOS:
            if codigo not in idiomas:
                idiomas.append(codigo)
        else:
            no_reconocidos.append(str(valor))

    activo = _primero("activo", "opt_in", "suscrito")
    if activo is None:
        activo = not bool(perfil.get("opt_out"))
    idioma = _primero("idioma", "idioma_recomendacion", "language") or "ca"

    return {
        "activo": bool(activo),
        "idioma_recomendacion": _validar_idioma(idioma),
        "generos": _canonicos(
            _primero("generos", "generes", "genres"), _ALIAS_GENEROS),
        "temas": _canonicos(
            _primero("temas", "temes", "themes"), _ALIAS_TEMAS),
        "idiomas": sorted(idiomas),
        "no_reconocidos": no_reconocidos,
    }


def filtrar_catalogo(perfil=None, libros=None):
    """Llibres que encaixen amb el perfil (sense perfil: tot el catàleg).

    Dins de cada criteri és un «o» (qualsevol gènere demanat serveix);
    entre criteris és un «i» (gènere I tema I idioma original).
    """
    p = normalizar_perfil(perfil) if not _es_perfil_canonico(perfil) \
        else perfil
    salida = []
    for libro in (CATALOGO if libros is None else libros):
        if p["generos"] and not set(p["generos"]) & set(libro["generos"]):
            continue
        if p["temas"] and not set(p["temas"]) & set(libro["temas"]):
            continue
        if p["idiomas"] and libro["idioma_original"] not in p["idiomas"]:
            continue
        salida.append(libro)
    return salida


def _es_perfil_canonico(perfil):
    return isinstance(perfil, dict) and "idioma_recomendacion" in perfil \
        and "no_reconocidos" in perfil


def _fecha(valor):
    if valor is None:
        return date.today()
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, date):
        return valor
    return date.fromisoformat(str(valor).strip())


def semana_iso(fecha=None):
    """(any ISO, setmana ISO, dilluns) de la data donada."""
    dia = _fecha(fecha)
    iso = dia.isocalendar()
    lunes = dia - timedelta(days=dia.isoweekday() - 1)
    return iso[0], iso[1], lunes


def _ids_historial(historial):
    """Accepta llista d'ids, llista d'entrades {id,...} o {vistos:[...]}."""
    if not historial:
        return []
    if isinstance(historial, dict):
        historial = historial.get("vistos") or historial.get("ids") or []
    ids = []
    for entrada in historial:
        lid = entrada.get("id") if isinstance(entrada, dict) else entrada
        if lid and lid not in ids:
            ids.append(str(lid))
    return ids


def _permutacion(libros, firma_perfil, ciclo):
    """Ordre determinista del cicle: hash de (perfil, cicle, id).

    Cada cicle té un ordre nou. Perquè ni sense historial hi hagi mai
    el mateix llibre dues setmanes seguides en creuar de cicle, si el
    primer del cicle coincideix amb l'últim de l'anterior es bescanvia
    amb el segon (l'últim d'un cicle mai no es toca si n'hi ha >2, així
    que la comprovació és estable).
    """
    def clave(libro):
        semilla = "%s|%d|%s" % (firma_perfil, ciclo, libro["id"])
        return hashlib.sha256(semilla.encode("utf-8")).hexdigest()
    orden = sorted(libros, key=clave)
    if len(orden) > 2 and ciclo > 0:
        anterior = sorted(
            libros,
            key=lambda l: hashlib.sha256(
                ("%s|%d|%s" % (firma_perfil, ciclo - 1, l["id"]))
                .encode("utf-8")).hexdigest())
        if orden[0]["id"] == anterior[-1]["id"]:
            orden[0], orden[1] = orden[1], orden[0]
    return orden


_TXT = {
    "ca": {
        "tema": "Tema", "extension": "Extensió aproximada",
        "palabras": "paraules", "fuente": "On llegir-lo legalment",
        "dominio_publico": "domini públic",
        "por_que": "Per què captiva", "idea": "Recurs / idea clau",
        "pregunta": "Pregunta per pensar",
        "sin_cita": "Sense cites: el ganxo és una lectura, no una cita "
                    "de l'obra.",
        "asunto": "La recomanació de la setmana: %s",
        "saludo": "Aquesta setmana, un clàssic per descobrir:",
        "opt_out": "Si no vols rebre més recomanacions, desactiva-les "
                   "a LibraryDS.",
        "niveles": {"breve": "breu", "media": "mitjana",
                    "larga": "llarga"},
    },
    "es": {
        "tema": "Tema", "extension": "Extensión aproximada",
        "palabras": "palabras", "fuente": "Dónde leerlo legalmente",
        "dominio_publico": "dominio público",
        "por_que": "Por qué atrapa", "idea": "Recurso / idea clave",
        "pregunta": "Pregunta para pensar",
        "sin_cita": "Sin citas: el gancho es una lectura, no una cita "
                    "de la obra.",
        "asunto": "La recomendación de la semana: %s",
        "saludo": "Esta semana, un clásico por descubrir:",
        "opt_out": "Si no quieres recibir más recomendaciones, "
                   "desactívalas en LibraryDS.",
        "niveles": {"breve": "breve", "media": "media",
                    "larga": "larga"},
    },
    "en": {
        "tema": "Theme", "extension": "Approximate length",
        "palabras": "words", "fuente": "Where to read it legally",
        "dominio_publico": "public domain",
        "por_que": "Why it hooks you", "idea": "Key device / idea",
        "pregunta": "A question to think about",
        "sin_cita": "No quotations: the hook is a reading, not a quote "
                    "from the work.",
        "asunto": "This week's recommendation: %s",
        "saludo": "This week, a classic to discover:",
        "opt_out": "If you no longer want recommendations, turn them "
                   "off in LibraryDS.",
        "niveles": {"breve": "short", "media": "medium",
                    "larga": "long"},
    },
}


def construir_recomendacion(libro, idioma="ca", fecha=None):
    """Recomanació presentable d'un llibre, en l'idioma demanat."""
    idioma = _validar_idioma(idioma)
    txt = _TXT[idioma]
    ano, semana, lunes = semana_iso(fecha)
    gancho = libro["gancho"][idioma]
    ext = libro["extension_aprox"]
    return {
        "id": libro["id"],
        "titulo": libro["titulo"],
        "autor": libro["autor"],
        "ano_publicacion": libro["ano_publicacion"],
        "idioma_original": libro["idioma_original"],
        "idioma_recomendacion": idioma,
        "semana": {"ano_iso": ano, "semana_iso": semana,
                   "lunes": lunes.isoformat(),
                   "etiqueta": "%04d-W%02d" % (ano, semana)},
        "generos": [GENEROS[g][idioma] for g in libro["generos"]],
        "temas": [TEMAS[t][idioma] for t in libro["temas"]],
        "extension_aprox": {
            "palabras_aprox": ext["palabras_aprox"],
            "aproximada": True,
            "nivel": txt["niveles"][ext["nivel"]],
        },
        "fuente_legal": {
            "tipo": txt["dominio_publico"],
            "donde_buscar": list(libro["fuente_legal"]["donde_buscar"]),
            "enlace": libro["fuente_legal"]["enlace"],
        },
        "gancho": {
            "por_que_captiva": gancho["por_que_captiva"],
            "tema": ", ".join(TEMAS[t][idioma] for t in libro["temas"]),
            "recurso_o_idea_clave": gancho["recurso_o_idea_clave"],
            "pregunta_para_pensar": gancho["pregunta_para_pensar"],
        },
        "cita": None,
        "nota_citas": txt["sin_cita"],
    }


def recomendacion_semanal(fecha=None, perfil=None, historial=None,
                          idioma=None):
    """La recomanació d'aquesta setmana ISO per a aquest perfil.

    Determinista i sense repetició fins a exhaurir el catàleg filtrat:
    les setmanes consecutives recorren una permutació fixa del catàleg
    (llavor = perfil + cicle). Si es passa ``historial`` (ids ja vistos,
    serialitzable), el llibre triat mai no és un de vist mentre en
    quedin de nous; quan s'exhaureixen, comença un cicle nou
    (``nuevo_ciclo: True``) evitant repetir l'últim si hi ha alternativa.

    Retorna sempre un dict serialitzable en JSON amb ``estado``:
    ``ok`` | ``opt_out`` | ``sin_resultados``, la ``recomendacion``
    (o None) i l'``historial`` actualitzat per desar.
    """
    p = normalizar_perfil(perfil)
    if idioma is not None:
        p["idioma_recomendacion"] = _validar_idioma(idioma)
    ano, semana, lunes = semana_iso(fecha)
    etiqueta = "%04d-W%02d" % (ano, semana)
    vistos = _ids_historial(historial)
    base = {
        "semana": {"ano_iso": ano, "semana_iso": semana,
                   "lunes": lunes.isoformat(), "etiqueta": etiqueta},
        "perfil": p,
        "avisos": (["no_reconocidos: %s" % ", ".join(p["no_reconocidos"])]
                   if p["no_reconocidos"] else []),
    }

    if not p["activo"]:
        return dict(base, estado="opt_out", recomendacion=None,
                    nuevo_ciclo=False,
                    historial={"vistos": vistos,
                               "ultima_semana": etiqueta})

    libros = filtrar_catalogo(p)
    if not libros:
        return dict(base, estado="sin_resultados", recomendacion=None,
                    nuevo_ciclo=False,
                    historial={"vistos": vistos,
                               "ultima_semana": etiqueta})

    firma = json.dumps({k: p[k] for k in ("generos", "temas", "idiomas")},
                       sort_keys=True)
    # Setmana contínua (dilluns / 7): la posició dins el cicle avança
    # d'una en una cada setmana, sense salts ni repeticions.
    ordinal = lunes.toordinal() // 7
    ciclo, posicion = divmod(ordinal, len(libros))
    orden = _permutacion(libros, firma, ciclo)

    vistos_en_pool = [i for i in vistos
                      if any(l["id"] == i for l in libros)]
    nuevo_ciclo = len(vistos_en_pool) >= len(libros)
    if nuevo_ciclo:
        # Cicle nou: l'historial es reinicia; s'evita repetir l'últim.
        elegido = orden[posicion]
        if len(libros) > 1 and vistos and elegido["id"] == vistos[-1]:
            elegido = orden[(posicion + 1) % len(libros)]
        vistos = []
    else:
        # Des de la posició de la setmana, el primer no vist.
        elegido = None
        for desplazamiento in range(len(orden)):
            candidato = orden[(posicion + desplazamiento) % len(orden)]
            if candidato["id"] not in vistos_en_pool:
                elegido = candidato
                break

    recomendacion = construir_recomendacion(
        elegido, p["idioma_recomendacion"], fecha)
    return dict(
        base, estado="ok", recomendacion=recomendacion,
        nuevo_ciclo=nuevo_ciclo,
        catalogo_filtrado=len(libros),
        historial={"vistos": vistos + [elegido["id"]],
                   "ultima_semana": etiqueta})


def preparar_envio(resultado, canal="correo"):
    """Contracte d'enviament futur: prepara el text, NO envia res.

    Sense destinatari, sense adreces, sense xarxa. El resultat porta
    ``estado: no_enviado`` i ``requiere_decision_albert: True``:
    activar enviaments reals (correu/notificació) és una decisió
    d'Albert, amb opt-in real de cada usuari.
    """
    if canal not in CANALES_ENVIO:
        raise ValueError("canal no suportat: %r (%s)"
                         % (canal, "/".join(CANALES_ENVIO)))
    if not resultado or resultado.get("estado") != "ok" \
            or not resultado.get("recomendacion"):
        return {"estado": "no_enviado", "canal": canal,
                "motivo": (resultado or {}).get("estado", "sin_datos"),
                "destinatario": None, "asunto": None, "cuerpo": None,
                "requiere_decision_albert": True}

    rec = resultado["recomendacion"]
    txt = _TXT[rec["idioma_recomendacion"]]
    gancho = rec["gancho"]
    ext = rec["extension_aprox"]
    lineas = [
        txt["saludo"],
        "",
        "%s — %s (%d)" % (rec["titulo"], rec["autor"],
                          rec["ano_publicacion"]),
        "%s: %s" % (txt["por_que"], gancho["por_que_captiva"]),
        "%s: %s" % (txt["tema"], gancho["tema"]),
        "%s: %s" % (txt["idea"], gancho["recurso_o_idea_clave"]),
        "%s: %s" % (txt["pregunta"], gancho["pregunta_para_pensar"]),
        "%s: ~%d %s (%s)" % (txt["extension"], ext["palabras_aprox"],
                             txt["palabras"], ext["nivel"]),
        "%s: %s (%s)" % (txt["fuente"],
                         ", ".join(rec["fuente_legal"]["donde_buscar"]),
                         rec["fuente_legal"]["tipo"]),
        "",
        txt["opt_out"],
    ]
    return {
        "estado": "no_enviado",
        "canal": canal,
        "idioma": rec["idioma_recomendacion"],
        "semana": rec["semana"]["etiqueta"],
        "libro_id": rec["id"],
        "destinatario": None,
        "asunto": txt["asunto"] % rec["titulo"],
        "cuerpo": "\n".join(lineas),
        "requiere_decision_albert": True,
    }


# ----------------------------------------------------------------------
# Estat per usuari dins l'app (opt-in persistent + rotació)
# ----------------------------------------------------------------------
def estado_inicial():
    """Estat d'un usuari que encara no ha dit res: opt-in pendent.

    `activo: None` vol dir «no preguntat»: dins l'app pot veure el
    llibre de la setmana si el demana (prémer el botó és l'acció),
    però no rep res recurrent ni cap correu fins que digui que sí.
    """
    return {"activo": None, "idioma": "ca", "generos": [], "temas": [],
            "idiomas": [], "historial": {"vistos": [],
                                         "ultima_semana": None},
            "ultimo": None, "correo_consentimiento": False,
            "ultimo_envio_semana": None, "ultimo_envio_ts": None}


def normalizar_estado(estado=None):
    """Estat desat (pot venir d'un JSON antic) -> forma canònica segura."""
    base = estado_inicial()
    if not isinstance(estado, dict):
        return base
    if estado.get("activo") in (True, False, None):
        base["activo"] = estado.get("activo")
    idioma = str(estado.get("idioma") or "ca").lower()
    base["idioma"] = idioma if idioma in IDIOMAS_SOPORTADOS else "ca"
    for clave in ("generos", "temas", "idiomas"):
        valor = estado.get(clave)
        base[clave] = list(valor) if isinstance(valor, list) else []
    historial = estado.get("historial")
    if isinstance(historial, dict):
        base["historial"] = {
            "vistos": _ids_historial(historial),
            "ultima_semana": historial.get("ultima_semana")}
    ultimo = estado.get("ultimo")
    if isinstance(ultimo, dict) and ultimo.get("id") \
            and ultimo.get("semana"):
        base["ultimo"] = {"id": str(ultimo["id"]),
                          "semana": str(ultimo["semana"])}
    base["correo_consentimiento"] = bool(
        estado.get("correo_consentimiento"))
    semana_envio = estado.get("ultimo_envio_semana")
    base["ultimo_envio_semana"] = (
        str(semana_envio) if semana_envio else None)
    ts_envio = estado.get("ultimo_envio_ts")
    base["ultimo_envio_ts"] = (
        float(ts_envio) if isinstance(ts_envio, (int, float)) else None)
    return base


def actualizar_preferencias(estado, cambios):
    """Aplica preferències de l'usuari; retorna l'estat nou (còpia).

    Només s'accepten claus conegudes. Desactivar (`activo: False`)
    també apaga el consentiment de correu: qui diu que no vol
    recomanacions no rep correus de recomanacions.
    """
    nuevo = normalizar_estado(estado)
    cambios = cambios or {}
    if "activo" in cambios:
        nuevo["activo"] = bool(cambios["activo"])
        if not nuevo["activo"]:
            nuevo["correo_consentimiento"] = False
    if "idioma" in cambios:
        nuevo["idioma"] = _validar_idioma(cambios["idioma"])
    for clave in ("generos", "temas", "idiomas"):
        if clave in cambios:
            valor = cambios[clave]
            if isinstance(valor, str):
                valor = [v for v in valor.split(",") if v.strip()]
            nuevo[clave] = list(valor or [])
    if "correo_consentimiento" in cambios:
        nuevo["correo_consentimiento"] = bool(
            cambios["correo_consentimiento"]) and nuevo["activo"] is True
    return nuevo


def recomendacion_para_usuario(estado=None, fecha=None, idioma=None):
    """(resultado, estado_nuevo) per a un usuari concret, dins l'app.

    - `activo: False` -> opt_out, sense llibre (i l'estat no canvia).
    - Mateixa setmana ISO que l'última servida -> el MATEIX llibre,
      sense avançar l'historial: recarregar la pàgina no crema
      recomanacions.
    - Setmana nova -> següent de la rotació amb historial desat
      (sense repetir fins a exhaurir el catàleg filtrat).
    El resultat porta `opt_in` (True/False/None) i
    `envio_correo` amb la porta d'enviament tancada per defecte.
    """
    est = normalizar_estado(estado)
    ano, semana, lunes = semana_iso(fecha)
    etiqueta = "%04d-W%02d" % (ano, semana)
    lang = _validar_idioma(idioma or est["idioma"])
    if est["activo"] is False:
        resultado = {"estado": "opt_out", "recomendacion": None,
                     "opt_in": False,
                     "semana": {"ano_iso": ano, "semana_iso": semana,
                                "lunes": lunes.isoformat(),
                                "etiqueta": etiqueta}}
        resultado["envio_correo"] = preparar_envio_correo(
            resultado, consentimiento=False,
            destinatario_confirmado=False)
        return resultado, est
    # Mateixa setmana: el mateix llibre, historial intacte.
    if est["ultimo"] and est["ultimo"]["semana"] == etiqueta:
        libro = next((l for l in CATALOGO
                      if l["id"] == est["ultimo"]["id"]), None)
        if libro is not None:
            resultado = {
                "estado": "ok", "opt_in": est["activo"],
                "opt_in_pendiente": est["activo"] is None,
                "misma_semana": True,
                "semana": {"ano_iso": ano, "semana_iso": semana,
                           "lunes": lunes.isoformat(),
                           "etiqueta": etiqueta},
                "recomendacion": construir_recomendacion(
                    libro, lang, fecha),
                "historial": est["historial"],
            }
            resultado["envio_correo"] = preparar_envio_correo(
                resultado,
                consentimiento=est["correo_consentimiento"],
                destinatario_confirmado=False)
            return resultado, est
    perfil = {"activo": True, "idioma": lang,
              "generos": est["generos"], "temas": est["temas"],
              "idiomas": est["idiomas"]}
    resultado = recomendacion_semanal(
        fecha=fecha, perfil=perfil, historial=est["historial"])
    resultado["opt_in"] = est["activo"]
    resultado["opt_in_pendiente"] = est["activo"] is None
    resultado["misma_semana"] = False
    nuevo = normalizar_estado(est)
    if resultado.get("estado") == "ok" and resultado.get("recomendacion"):
        nuevo["historial"] = resultado["historial"]
        nuevo["ultimo"] = {"id": resultado["recomendacion"]["id"],
                           "semana": etiqueta}
    resultado["envio_correo"] = preparar_envio_correo(
        resultado, consentimiento=est["correo_consentimiento"],
        destinatario_confirmado=False)
    return resultado, nuevo


def preparar_envio_correo(resultado, consentimiento=False,
                          destinatario_confirmado=False,
                          activado_global=False):
    """Porta d'enviament per correu: preparada i TANCADA per defecte.

    Calen les tres condicions a la vegada (activació global decidida
    per Albert + consentiment explícit de l'usuari + destinatari
    confirmat) perquè el text quedi «listo_para_enviar». Fins i tot
    llavors, aquest mòdul NO envia: retorna el text preparat perquè
    la infraestructura de correu existent (`correo_envio.py`, amb les
    seves regles de baixa) el pugui enviar el dia que s'activi.
    Sense les tres condicions ni tan sols es prepara el cos amb
    destinatari: `destinatario` és sempre None aquí.
    """
    faltan = []
    if not activado_global:
        faltan.append("activacion_global_desactivada")
    if not consentimiento:
        faltan.append("sin_consentimiento")
    if not destinatario_confirmado:
        faltan.append("destinatario_no_confirmado")
    if faltan:
        return {"estado": "no_enviado", "canal": "correo",
                "motivo": "desactivado_por_defecto",
                "faltan": faltan, "destinatario": None,
                "asunto": None, "cuerpo": None,
                "requiere_decision_albert": True}
    envio = preparar_envio(resultado, canal="correo")
    if envio.get("estado") == "no_enviado" and envio.get("cuerpo"):
        envio["estado"] = "listo_para_enviar"
    envio["requiere_decision_albert"] = False
    return envio


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Recomanació setmanal de LibraryDS (local, "
                    "no envia res).")
    parser.add_argument("--fecha", help="data ISO (per defecte, avui)")
    parser.add_argument("--idioma", default="ca", choices=IDIOMAS_SOPORTADOS,
                        help="idioma de la recomanació")
    parser.add_argument("--generos", help="gèneres separats per comes")
    parser.add_argument("--temas", help="temes separats per comes")
    parser.add_argument("--idiomas",
                        help="idiomes originals separats per comes")
    parser.add_argument("--opt-out", action="store_true",
                        help="simula un usuari que no vol recomanacions")
    args = parser.parse_args(argv)
    perfil = {"idioma": args.idioma, "generos": args.generos,
              "temas": args.temas, "idiomas": args.idiomas,
              "opt_out": args.opt_out}
    resultado = recomendacion_semanal(fecha=args.fecha, perfil=perfil)
    resultado["envio_preparado"] = preparar_envio(resultado)
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
