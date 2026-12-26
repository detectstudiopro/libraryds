#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Correcció àrab lleugera i local (26/12/2026).

Prova real d'Albert: un text àrab amb desenes d'errors plantats donava
**0 errors i cap avís** en automàtic (el detector no veia l'alfabet
àrab, queia a castellà amb cobertura «completa»). Aquest mòdul és la
part de regles pròpies; la detecció d'alfabet viu a
`capa_linguistica.detectar_idioma` i l'avís honest a
`correccion.revisar`.

Mateixa regla d'or que `correccion.py`: **precisió abans que
cobertura**. Llistes tancades i contextos estrets; el que no es pot
decidir sense anàlisi morfològica real no es marca. LanguageTool
local (que sí que té àrab a la VPS) hi afegeix la seva revisió,
filtrada a `correccion.py` perquè els seus suggeriments hunspell
àrabs són bruts («احمد» -> «احمدا ن») i no s'han d'aplicar mai sols.

Cobertura:
  · hamza inicial en llista tancada (أحمد، أحد، الأيام، إلى، أنا، أين…)
  · أنْ / أنّ amb context tancat (قرر أن يذهب، يبدو أنني، رغم أن…)
  · tanwīn adverbial sense signe (جداً، تقريباً، كثيراً، مبكراً…)
  · ة escrita ه en adjectius tancats darrere nom femení (سنوات طويلة)
  · الذي/التي amb antecedent tancat (الناس الذين، المدينة التي)
  · لم + verb amb alif sobrant (لم يره, no «لم يراه»)
  · alif al-fāriqa absent (وعدوا، يلتقوا)
  · desenes en genitiu darrere preposició (من ثلاثين)
  · NO es marca el tanwīn de predicat/objecte (كان الجو جميل,
    مكان فارغ): és vocalització oculta, no error inequívoc
    (criteri d'Albert, 26/12/2026). Tampoc رجل كبير في العمر,
    لا أحد كان يعرف, سوف يصل, قصص مختلفة ni مرة أخرى.
  · dual amb verb plural (الاثنان يتحدثان)
  · هذا/هذه amb nom tancat; puntuació de diàleg (قال: هل…؟) i
    signes llatins , ? ; entre paraules àrabs -> ، ؟ ؛

Límits declarats: sense analitzador morfològic no es marquen
concordances llunyanes, casos (iʿrāb) generals ni hamza fora de
llista. Un text correcte no s'ha de marcar: controls nets a
`pruebas_gramatica_ar.py`.

Contracte de sortida: el mateix dict d'error que `correccion.anadir`.
"""

import re

_RE_PALABRA = re.compile(
    r"[ء-غف-يً-ْٰ-ۓ]+")
_RE_ARABE = re.compile(r"[؀-ۿݐ-ݿࢠ-ࣿ]")


def _tokens(texto):
    return [(m.start(), m.end(), m.group(0))
            for m in _RE_PALABRA.finditer(texto)]


def _afegir(errores, texto, regla, offset, length, palabra, mensaje,
            motivo, reemplazo=None, sugerencias=None, tipo="gramática"):
    errores.append({
        "tipo": tipo, "regla": regla,
        "offset": offset, "length": length, "palabra": palabra,
        "mensaje": mensaje, "motivo": motivo,
        "sugerencias": sugerencias if sugerencias is not None
        else ([reemplazo] if reemplazo else []),
        "reemplazo": reemplazo,
        "contexto": texto[max(0, offset - 45):offset + length + 45],
    })


# ── Llistes tancades ──────────────────────────────────────────────────────
# Hamza inicial (qaṭʿ) que gairebé mai no s'escriu sense signe en
# àrab formal. Fora de llista no es toca: ابن/اسم/امرأة porten hamza
# waṣl i s'escriuen sense, correctament.
_HAMZA = {
    "احمد": "أحمد", "ابراهيم": "إبراهيم", "اسماعيل": "إسماعيل",
    "اسحاق": "إسحاق", "ايوب": "أيوب", "ادم": "آدم",
    "احد": "أحد", "اخر": "آخر", "اخرى": "أخرى", "اكثر": "أكثر",
    "اقل": "أقل", "اكبر": "أكبر", "اصغر": "أصغر", "افضل": "أفضل",
    "اول": "أول", "اولى": "أولى", "اجاب": "أجاب", "اراد": "أراد",
    "اصبح": "أصبح", "امسى": "أمسى", "انا": "أنا", "انت": "أنت",
    "انتم": "أنتم", "انتن": "أنتن", "اين": "أين", "الى": "إلى",
    "اليه": "إليه", "اليها": "إليها", "اليهم": "إليهم",
    "اليك": "إليك", "الينا": "إلينا", "امامه": "أمامه",
    "امام": "أمام", "الان": "الآن", "ايام": "أيام",
    "اشجار": "أشجار", "اسبوع": "أسبوع", "انسان": "إنسان",
    "ايمان": "إيمان", "الايام": "الأيام", "الاشجار": "الأشجار",
    "الانسان": "الإنسان", "الايمان": "الإيمان",
    "الاسبوع": "الأسبوع", "الاربعاء": "الأربعاء",
    "الاول": "الأول", "الاولى": "الأولى", "الاخر": "الآخر",
    "الاخرى": "الأخرى", "الاكثر": "الأكثر", "الاقل": "الأقل",
    "الاكبر": "الأكبر", "الافضل": "الأفضل", "الاب": "الأب",
    "الام": "الأم", "الاخ": "الأخ", "الاخت": "الأخت",
    "لان": "لأن", "لانني": "لأنني", "لانه": "لأنه",
    "لانها": "لأنها", "لانهم": "لأنهم", "لانك": "لأنك",
    "لاننا": "لأننا", "اخيرا": "أخيراً", "ايضا": "أيضاً",
    "ابدا": "أبداً", "اهلا": "أهلاً", "احيانا": "أحياناً",
    "اولا": "أولاً",
}
# أنْ/أنّ: «ان» sol no es marca (podria ser إنْ condicional); només
# darrere d'aquests contextos tancats o amb pronom sufixat.
_AN_PREV = {
    "يجب", "قرر", "يريد", "تريد", "نريد", "يمكن", "حاول", "يحاول",
    "رغم", "حتى", "كيف", "يبدو", "اكتشف", "علم", "عرف", "قال",
    "ظن", "اعتقد", "لاحظ", "شعر", "قبل", "دون", "وعد", "وعدوا",
    "اتفقوا", "وعدو", "عليه", "عليها", "عليهم", "بدا", "تبين", "اتضح",
}
_AN_PRONOMBRE = {
    "انني": "أنني", "انه": "أنه", "انها": "أنها", "انهم": "أنهم",
    "انهن": "أنهن", "انك": "أنك", "انكم": "أنكم", "انكن": "أنكن",
    "اننا": "أننا",
}
# Tanwīn al-fatḥ sense signe: adverbis i adjectius en acusatiu que
# en àrab formal porten ـاً. Llista tancada (مهما/كلما no en porten).
_TANWIN = {
    "جدا": "جداً", "تقريبا": "تقريباً", "كثيرا": "كثيراً",
    "قليلا": "قليلاً", "قريبا": "قريباً", "بعيدا": "بعيداً",
    "مبكرا": "مبكراً", "سريعا": "سريعاً", "بطيئا": "بطيئاً",
    "جيدا": "جيداً", "حسنا": "حسناً", "شكرا": "شكراً",
    "مرحبا": "مرحباً", "سهلا": "سهلاً", "دائما": "دائماً",
    "غالبا": "غالباً", "فورا": "فوراً", "حالا": "حالاً",
    "معا": "معاً", "جميعا": "جميعاً", "ثانيا": "ثانياً",
    "ثالثا": "ثالثاً", "متأخرا": "متأخراً", "مباشرا": "مباشراً",
    "نهائيا": "نهائياً", "تماما": "تماماً", "فعلا": "فعلاً",
    "حقا": "حقاً", "طبعا": "طبعاً", "مثلا": "مثلاً",
    "خصوصا": "خصوصاً", "عموما": "عموماً", "يوميا": "يومياً",
    "سنويا": "سنوياً", "شهريا": "شهرياً", "اسبوعيا": "أسبوعياً",
}
# ة escrita ه: adjectius femenins tancats. La ه final també és
# pronom («كتابه»), per això s'exigeix nom femení o pronom femení
# just abans.
_TA_MARBUTA = {
    "طويله": "طويلة", "جميله": "جميلة", "كبيره": "كبيرة",
    "صغيره": "صغيرة", "جديده": "جديدة", "قديمه": "قديمة",
    "سعيده": "سعيدة", "حزينه": "حزينة", "قصيره": "قصيرة",
    "بعيده": "بعيدة", "قريبه": "قريبة", "سريعه": "سريعة",
    "بطيئه": "بطيئة", "جيده": "جيدة", "صعبه": "صعبة",
    "سهله": "سهلة", "واضحه": "واضحة", "هادئه": "هادئة",
    "متعبه": "متعبة", "مشغوله": "مشغولة", "وحيده": "وحيدة",
    "غاضبه": "غاضبة", "مزدحمه": "مزدحمة", "مغلقه": "مغلقة",
    "فارغه": "فارغة", "نظيفه": "نظيفة", "واسعه": "واسعة",
    "ضيقه": "ضيقة", "عاليه": "عالية", "ثقيله": "ثقيلة",
    "خفيفه": "خفيفة", "قويه": "قوية", "ضعيفه": "ضعيفة",
    "غنيه": "غنية", "فقيره": "فقيرة", "مشهوره": "مشهورة",
    "معروفه": "معروفة", "مهمه": "مهمة", "خاصه": "خاصة",
    "عامه": "عامة", "كامله": "كاملة", "مختلفه": "مختلفة",
    "مستعده": "مستعدة", "قادره": "قادرة", "حاضره": "حاضرة",
    "غائبه": "غائبة", "مفتوحه": "مفتوحة", "مكسوره": "مكسورة",
    "مكتوبه": "مكتوبة",
}
_ADJETIVOS = {
    "جميل", "كبير", "صغير", "طويل", "قصير", "جديد", "قديم",
    "سعيد", "حزين", "مزدحم", "فارغ", "مغلق", "مفتوح", "نظيف",
    "واسع", "ضيق", "عالي", "ثقيل", "خفيف", "قوي", "ضعيف",
    "مشهور", "معروف", "مهم", "صعب", "سهل", "واضح", "هادئ",
    "متعب", "مشغول", "وحيد", "غاضب", "مستعد", "قادر", "حاضر",
    "غائب", "مختلف", "كامل", "خاص", "عام", "قريب", "بعيد",
    "سريع", "بطيء", "جيد", "مكسور", "مكتوب",
}
_NOMBRES_FEM = {
    "مدينة", "سيارة", "محطة", "مدرسة", "جامعة", "قرية", "دولة",
    "شركة", "قصة", "رسالة", "صورة", "نافذة", "غرفة", "شجرة",
    "زهرة", "سنة", "ليلة", "ساعة", "دقيقة", "حقيبة", "طاولة",
    "حديقة", "مكتبة", "مستشفى", "امرأة", "فتاة", "أم", "أخت",
}
_NOMBRES_MASC = {
    "رجل", "كتاب", "بيت", "منزل", "قطار", "طريق", "باب", "مكتب",
    "مقهى", "سوق", "جبل", "نهر", "بحر", "صديق", "ولد", "طالب",
    "معلم", "طبيب", "مهندس", "كاتب", "شاعر", "فنان", "مكان",
    "شخص", "يوم", "شهر", "عام", "وقت", "عمل", "درس", "سؤال",
}
# Objecte indefinit de وجد/رأى: noms comuns tancats (un nom propi
# en acusatiu també porta tanwīn, però no es marca per estil).
_OBJETO = _NOMBRES_MASC | _NOMBRES_FEM | {
    "سيارة", "حقيبة", "رسالة", "صورة", "قصة", "نافذة", "غرفة",
}
_DECENAS = {
    "عشرون": "عشرين", "ثلاثون": "ثلاثين", "أربعون": "أربعين",
    "اربعون": "أربعين", "خمسون": "خمسين", "ستون": "ستين",
    "سبعون": "سبعين", "ثمانون": "ثمانين", "تسعون": "تسعين",
}
_PREPOSICIONES = {"من", "في", "إلى", "الى", "على", "عن", "بعد",
                  "قبل", "بين", "لدى", "عند", "منذ", "حتى"}
_PASADO_WAW = {
    "وعدو": "وعدوا", "قالو": "قالوا", "ذهبو": "ذهبوا",
    "جلسو": "جلسوا", "كتبو": "كتبوا", "لعبو": "لعبوا",
    "وصلو": "وصلوا", "رجعو": "رجعوا", "خرجو": "خرجوا",
    "دخلو": "دخلوا", "وقفو": "وقفوا", "نظرو": "نظروا",
    "سمعو": "سمعوا", "عرفو": "عرفوا", "عملو": "عملوا",
    "سافرو": "سافروا", "انتظرو": "انتظروا", "تحدثو": "تحدثوا",
    "اجتمعو": "اجتمعوا", "اتفقو": "اتفقوا", "قررو": "قرروا",
    "حاولو": "حاولوا", "بدأو": "بدأوا", "جاءو": "جاءوا",
    "رأو": "رأوا", "مشو": "مشوا", "بقو": "بقوا", "دعو": "دعوا",
    "نسو": "نسوا", "رجو": "رجوا", "كانو": "كانوا",
    "اصبحو": "أصبحوا", "أصبحو": "أصبحوا",
}
_PRESENTE_WAW = {
    "يلتقو", "يجتمعو", "يتحدثو", "يذهبو", "يكتبو", "يلعبو",
    "يسافرو", "ينتظرو", "يرجعو", "يخرجو", "يدخلو", "يجلسو",
    "يقفو", "ينظرو", "يسمعو", "يعملو", "يحاولو", "يقررو",
    "يتفقو", "يصلو", "يأكلو", "ياكلو", "يشربو", "يدرسو",
    "يعرفو", "يوصلو", "يبدأو", "يبداو",
}
_YO_PRESENTE = {
    "اخرج": "أخرج", "اذهب": "أذهب", "اكتب": "أكتب",
    "اقرأ": "أقرأ", "اسمع": "أسمع", "اعرف": "أعرف",
    "افهم": "أفهم", "اشرب": "أشرب", "العب": "ألعب",
    "ادرس": "أدرس", "اعمل": "أعمل", "ارجع": "أرجع",
    "ادخل": "أدخل", "اجلس": "أجلس", "اقف": "أقف",
    "انظر": "أنظر", "اسافر": "أسافر", "انتظر": "أنتظر",
    "احاول": "أحاول", "استطيع": "أستطيع", "اريد": "أريد",
    "اعيش": "أعيش", "اسكن": "أسكن", "اتحدث": "أتحدث",
    "اتكلم": "أتكلم", "اشعر": "أشعر", "اعتقد": "أعتقد",
    "اظن": "أظن", "اكتشف": "أكتشف",
}
_KANA = {"كان", "كانت", "ليس", "ليست", "أصبح", "اصبح", "أصبحت",
         "اصبحت", "ظل", "ظلت", "بات", "باتت", "صار", "صارت"}
_VERBOS_DECIR = {"قال", "قالت", "سأله", "سألها", "سأل", "سألت",
                 "أجاب", "اجاب", "أجابت", "رد", "صرخ", "همس",
                 "وقال", "فقال", "وقالت", "وسأله", "وسألها",
                 "فأجاب", "واجاب"}
_INTERROGATIVAS = {"هل", "ماذا", "أين", "اين", "متى", "كيف",
                   "لماذا", "من", "ما", "كم", "أي", "اي"}


def _reglas_tokens(texto, errores, toks):
    for i, (ini, fin, w) in enumerate(toks):
        prev = toks[i - 1][2] if i else None
        nxt = toks[i + 1][2] if i + 1 < len(toks) else None
        # Hamza / tanwīn de llista tancada.
        if w in _HAMZA:
            _afegir(errores, texto, "ar_hamza", ini, fin - ini, w,
                    "«%s» se escribe con hamza: «%s»." % (w, _HAMZA[w]),
                    "Hamza qaṭʿ inicial: en árabe formal se escribe "
                    "siempre (أ/إ/آ), no se omite.",
                    reemplazo=_HAMZA[w], tipo="ortografía")
            continue
        if len(w) > 2 and w[0] in "وف" and w[1:] in _HAMZA \
                and w != "واحد":  # واحد = «uno», no و + أحد
            correcto = w[0] + _HAMZA[w[1:]]
            _afegir(errores, texto, "ar_hamza", ini, fin - ini, w,
                    "«%s» se escribe con hamza: «%s»." % (w, correcto),
                    "Hamza qaṭʿ inicial tras la conjunción: en "
                    "árabe formal se escribe siempre.",
                    reemplazo=correcto, tipo="ortografía")
            continue
        if prev in ("لم", "لن", "لا") and w in _YO_PRESENTE:
            _afegir(errores, texto, "ar_hamza", ini, fin - ini, w,
                    "«%s %s» debe ser «%s %s»."
                    % (prev, w, prev, _YO_PRESENTE[w]),
                    "Primera persona del presente: hamza qaṭʿ "
                    "(أخرج, no اخرج; el imperativo sí va sin).",
                    reemplazo=_YO_PRESENTE[w], tipo="ortografía")
            continue
        if w in _TANWIN:
            _afegir(errores, texto, "ar_tanwin", ini, fin - ini, w,
                    "«%s» lleva tanwīn: «%s»." % (w, _TANWIN[w]),
                    "Acusativo indefinido (tanwīn al-fatḥ): se "
                    "escribe ـاً, con el signo sobre el alif.",
                    reemplazo=_TANWIN[w], tipo="ortografía")
            continue
        # أنْ/أنّ en contexto tancat.
        if w == "ان" and any(
                toks[j][2] in _AN_PREV
                or (len(toks[j][2]) > 2 and toks[j][2][0] in "وف"
                    and toks[j][2][1:] in _AN_PREV)
                for j in range(max(0, i - 3), i)):
            _afegir(errores, texto, "ar_an", ini, fin - ini, w,
                    "«ان» aquí es «أن».",
                    "En este contexto la partícula es أنْ/أنّ, "
                    "con hamza; إنْ condicional no encaja aquí.",
                    reemplazo="أن", tipo="ortografía")
            continue
        if w in _AN_PRONOMBRE and prev and (
                prev in _AN_PREV
                or (len(prev) > 2 and prev[0] in "وف"
                    and prev[1:] in _AN_PREV)):
            _afegir(errores, texto, "ar_an", ini, fin - ini, w,
                    "«%s» se escribe «%s»." % (w, _AN_PRONOMBRE[w]),
                    "أنّ con pronombre sufijado lleva hamza.",
                    reemplazo=_AN_PRONOMBRE[w], tipo="ortografía")
            continue
        # ة escrita ه darrere nom/pronom femení.
        if w in _TA_MARBUTA and prev and (
                prev.endswith(("ة", "ات")) or prev in ("هي", "هذه",
                                                      "تلك")):
            _afegir(errores, texto, "ar_ta_marbuta", ini, fin - ini, w,
                    "«%s» termina en ة: «%s»." % (w, _TA_MARBUTA[w]),
                    "Femenino tras «%s»: la terminación es ة "
                    "(tāʾ marbūṭa), no ه." % prev,
                    reemplazo=_TA_MARBUTA[w], tipo="ortografía")
            continue
        # الذي/التي/الذين.
        if prev == "الناس" and w in ("الذي", "التي"):
            _afegir(errores, texto, "ar_relativo", ini, fin - ini, w,
                    "«الناس %s» debe ser «الناس الذين»." % w,
                    "الناس es plural: el relativo es الذين.",
                    reemplazo="الذين")
            continue
        if w == "الذي" and prev in _NOMBRES_FEM:
            _afegir(errores, texto, "ar_relativo", ini, fin - ini, w,
                    "«%s الذي» debe ser «%s التي»." % (prev, prev),
                    "Antecedente femenino: el relativo es التي.",
                    reemplazo="التي")
            continue
        if w == "التي" and prev in _NOMBRES_MASC:
            _afegir(errores, texto, "ar_relativo", ini, fin - ini, w,
                    "«%s التي» debe ser «%s الذي»." % (prev, prev),
                    "Antecedente masculino: el relativo es الذي.",
                    reemplazo="الذي")
            continue
        # هذا/هذه.
        if w == "هذه" and nxt in _NOMBRES_MASC:
            _afegir(errores, texto, "ar_demostrativo", ini, fin - ini, w,
                    "«هذه %s» debe ser «هذا %s»." % (nxt, nxt),
                    "Demostrativo masculino: هذا.", reemplazo="هذا")
            continue
        if w == "هذا" and nxt in _NOMBRES_FEM:
            _afegir(errores, texto, "ar_demostrativo", ini, fin - ini, w,
                    "«هذا %s» debe ser «هذه %s»." % (nxt, nxt),
                    "Demostrativo femenino: هذه.", reemplazo="هذه")
            continue
        # لم + verb amb alif sobrant (لم يره).
        if prev == "لم" and len(w) >= 4 and w.endswith("اه") \
                and w[0] in "يتناأ":
            correcto = w[:-2] + "ه"
            if correcto.startswith("ا"):
                correcto = "أ" + correcto[1:]
            _afegir(errores, texto, "ar_yusivo", ini, fin - ini, w,
                    "«لم %s» debe ser «لم %s»." % (w, correcto),
                    "Tras لم el verbo va en yusivo: cae la vocal "
                    "débil final (يراه -> يره).",
                    reemplazo=correcto)
            continue
        # Alif al-fāriqa.
        if len(w) > 2 and w[0] in "وف" and w[1:] in _PASADO_WAW:
            correcto = w[0] + _PASADO_WAW[w[1:]]
            _afegir(errores, texto, "ar_alif_fariqa", ini, fin - ini, w,
                    "«%s» se escribe «%s»." % (w, correcto),
                    "Plural masculino pasado: واو الجماعة lleva "
                    "alif al-fāriqa (ـوا).",
                    reemplazo=correcto, tipo="ortografía")
            continue
        if w in _PASADO_WAW:
            _afegir(errores, texto, "ar_alif_fariqa", ini, fin - ini, w,
                    "«%s» se escribe «%s»." % (w, _PASADO_WAW[w]),
                    "Plural masculino pasado: واو الجماعة lleva "
                    "alif al-fāriqa (ـوا).",
                    reemplazo=_PASADO_WAW[w], tipo="ortografía")
            continue
        if w in _PRESENTE_WAW or (
                len(w) >= 5 and w[0] in "تن" and "ي" + w[1:]
                in _PRESENTE_WAW):
            _afegir(errores, texto, "ar_alif_fariqa", ini, fin - ini, w,
                    "«%s» se escribe «%sوا»." % (w, w[:-1]),
                    "Plural masculino: واو الجماعة lleva alif "
                    "al-fāriqa (ـوا).",
                    reemplazo=w + "ا", tipo="ortografía")
            continue
        # Desenes en genitiu darrere preposició.
        if w in _DECENAS and prev in _PREPOSICIONES:
            _afegir(errores, texto, "ar_decenas", ini, fin - ini, w,
                    "«%s %s» debe ser «%s %s»."
                    % (prev, w, prev, _DECENAS[w]),
                    "Tras preposición, las decenas van en genitivo "
                    "(ـين), no en nominativo (ـون).",
                    reemplazo=_DECENAS[w])
            continue
        # Dual amb verb plural.
        if prev in ("الاثنان", "الاثنتان", "هما") \
                and w.endswith("ون") and len(w) >= 5:
            _afegir(errores, texto, "ar_dual", ini, fin - ini, w,
                    "«%s %s» debe ser «%s %s»." % (prev, w, prev, w[:-2] + "ان"),
                    "Sujeto dual: el verbo va en dual (ـان), no "
                    "en plural (ـون).",
                    reemplazo=w[:-2] + "ان")
            continue


def _reglas_contexto(texto, errores, toks):
    """Diàleg sense dos punts: només suggeriment (millorable, no
    error inequívoc; criteri d'Albert 26/12/2026). El predicat de
    كان i l'objecte indefinit NO es marquen: tanwīn ocult."""
    for i, (ini, fin, w) in enumerate(toks):
        if w in _VERBOS_DECIR and i + 1 < len(toks) \
                and toks[i + 1][2] in _INTERROGATIVAS:
            entre = texto[fin:toks[i + 1][0]]
            if ":" not in entre and "：" not in entre:
                q_ini, q_fin, q = toks[i + 1]
                _afegir(errores, texto, "ar_dialogo", ini, q_fin - ini,
                        texto[ini:q_fin],
                        "Diálogo: mejor con dos puntos, «%s: %s…?»."
                        % (w, q),
                        "La pregunta directa tras «%s» se introduce "
                        "habitualmente con dos puntos; es mejora de "
                        "puntuación, no error inequívoco." % w,
                        reemplazo=None,
                        sugerencias=["%s: %s" % (w, q)],
                        tipo="puntuación")


def _reglas_signos(texto, errores):
    """Signes llatins entre àrab: , ? ; -> ، ؟ ؛"""
    for m in re.finditer(r"[,?;]", texto):
        antes = texto[max(0, m.start() - 12):m.start()]
        despues = texto[m.end():m.end() + 12]
        if _RE_ARABE.search(antes) and (
                _RE_ARABE.search(despues) or m.group(0) == "?"):
            correcto = {",": "،", "?": "؟", ";": "؛"}[m.group(0)]
            _afegir(errores, texto, "ar_signos", m.start(), 1,
                    m.group(0),
                    "En texto árabe se usa «%s», no «%s»."
                    % (correcto, m.group(0)),
                    "Puntuación árabe: ، ؟ ؛ en lugar de los "
                    "signos latinos.",
                    reemplazo=correcto, tipo="puntuación")


_REGLAS = ("ar_hamza", "ar_an", "ar_tanwin", "ar_ta_marbuta",
           "ar_relativo", "ar_demostrativo", "ar_yusivo",
           "ar_alif_fariqa", "ar_decenas", "ar_dual",
           "ar_dialogo", "ar_signos")


def reglas():
    return list(_REGLAS)


def gramatica_ar(texto, idioma="ar"):
    """Tots els hallazgos àrabs, ordenats per posició."""
    errores = []
    toks = _tokens(texto or "")
    if not toks:
        return errores
    _reglas_tokens(texto, errores, toks)
    _reglas_contexto(texto, errores, toks)
    _reglas_signos(texto, errores)
    errores.sort(key=lambda e: e["offset"])
    # Sense solapaments: mana el primer (p. ex. اخيرا hamza+tanwīn
    # ja ve resolt en una sola marca de la llista).
    limpios, ocupado = [], -1
    for e in errores:
        if e["offset"] < ocupado:
            continue
        limpios.append(e)
        ocupado = e["offset"] + max(1, e["length"])
    return limpios
