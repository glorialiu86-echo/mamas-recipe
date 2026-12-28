"""Keep translations separate from the family's original words."""

import json
import re

from django.conf import settings
from django.utils.translation.trans_real import parse_accept_lang_header


def primary(code):
    return code.split("-")[0].lower()


def negotiate(request, saved=""):
    supported = {primary(code): code for code, _ in settings.LANGUAGES}
    for choice in (saved, request.COOKIES.get(settings.LANGUAGE_COOKIE_NAME)):
        if choice in supported.values():
            return choice, primary(choice)
    fallback = None
    for lang, weight in parse_accept_lang_header(request.headers.get("Accept-Language", "")):
        code = primary(lang)
        if not weight or not re.fullmatch("[a-z]{2,3}", code):
            continue
        if code in supported:
            return supported[code], code
        fallback = fallback or code
    # An unsupported language may still have a family translation. It cannot
    # trigger a paid translation. The interface falls back to English.
    return settings.LANGUAGE_CODE, fallback or primary(settings.LANGUAGE_CODE)


def preferred(request):
    return getattr(request, "reader_target", None) or negotiate(request)[1]


def origin(doc):
    from . import places

    code, area = places.canonical(doc.get("country", ""), doc.get("region", ""))
    return {"country": code, "region": area}


RECIPE_TEXT_FIELDS = (
    "title",
    "pride",
    "cues",
    "tools",
    "conditions",
    "substitutes",
    "storage",
    "unknown",
    "notes",
)


def lines(doc, *, extras=True):
    texts = [doc.get(k) for k in RECIPE_TEXT_FIELDS]
    texts += [i["name"] for i in doc["ingredients"]] + doc["steps"]
    texts += doc.get("highlights", [])
    texts += [i.get("original") for i in doc["ingredients"]]
    if extras:
        texts += [
            doc.get("yield_text"),
            doc.get("relation"),
            *doc.get("festivals", []),
            doc.get("city"),
        ]
    return list(dict.fromkeys(filter(None, texts)))


def prior_sources(doc):
    if doc.get("city"):
        yield lines(dict(doc, city=""))
    yield lines(doc, extras=False)
    if doc.get("tools"):
        previous = dict(doc, tools="")
        yield lines(previous, extras=False)
        yield lines(previous)


def saved_bundle(page):
    """Read earlier ordered arrays without shifting any of their translations."""
    current = lines(page.doc)
    result = {}
    for code, values in page.translations.items():
        result[code] = values
        if len(values) < len(current):
            for old in prior_sources(page.doc):
                if len(values) == len(old):
                    mapped = dict(zip(old, values, strict=True))
                    result[code] = [mapped.get(text, text) for text in current]
                    break
    return result


# Keep this aligned with sameNumbers in album.js. This detects common
# token changes, not the meaning of natural-language instructions.
NUMBER_TOKEN = (
    r"[+−-]?(?:\d+(?:[.,/:⁄／：．，]\d+)*|[¼½¾⅐-⅞])"
    r"(?:[ \t\u00a0\u202f\u3000]*(?:°[ \t\u00a0\u202f\u3000]*[CF]|℃|℉|%|‰|"
    r"(?:kg|mg|g|ml|l|tsp|tbsp|oz|lb)(?![a-z])))?"
)


def numbers(text):
    tokens = re.findall(NUMBER_TOKEN, text, flags=re.I)
    return [re.sub(r"[ \t\u00a0\u202f\u3000]", "", token) for token in tokens]


# A written count may become digits in a translation. Other uses of 一
# (e.g. 炒一炒) need not be translated as a number. Explicit quantities,
# signs, fractions and units must still match in order.
HAN_COUNT = r"[零〇一二两兩三四五六七八九十百千万萬亿億]+"
HAN_DIGITS = dict(zip("零一二三四五六七八九〇两兩", "0123456789022", strict=True))


# Common standalone counts and ordinals. Share the same vocabulary with
# the editor. A word can account for a bare integer, never a measured token.
COUNT_WORDS = {
    word: str(value)
    for value, forms in enumerate(
        (
            "zero cero zéro null 영 공",
            "one first uno un una primer primero primera primo prima premier première um uma primeiro primeira eins ein eine einer einem einen erste ersten 하나 한 첫",
            "two second dos segundo segunda due secondo seconda deux deuxième dois duas zwei zweite zweiten 둘 두",
            "three third tres tercer tercero tercera tre terzo terza trois troisième três terceiro terceira drei dritte dritten 셋 세",
            "four fourth cuatro cuarto cuarta quattro quarto quarta quatre quatrième quatro vier vierte vierten 넷 네",
            "five fifth cinco quinto quinta cinque cinq cinquième fünf fünfte fünften 다섯",
            "six sixth seis sexto sexta sei sesto sesta sixième sechs sechste sechsten 여섯",
            "seven seventh siete séptimo séptima sette settimo settima sept septième sete sétimo sétima sieben siebte siebten 일곱",
            "eight eighth ocho octavo octava otto ottavo ottava huit huitième oito oitavo oitava acht achte achten 여덟",
            "nine ninth nueve noveno novena nove nono nona neuf neuvième neun neunte neunten 아홉",
            "ten tenth diez décimo décima dieci decimo decima dix dixième dez zehn zehnte zehnten 열",
            "eleven once undici onze elf 열한",
            "twelve doce dodici douze doze zwölf 열두",
        )
    )
    for word in forms.split()
}
COUNT_TOKEN = rf"({HAN_COUNT}|[a-zÀ-ÖØ-öø-ÿ가-힣]+)|{NUMBER_TOKEN}"


def written_count(word):
    if word.lower() in COUNT_WORDS:
        return COUNT_WORDS[word.lower()]
    text = "".join(HAN_DIGITS.get(c, c) for c in word)
    if re.fullmatch(r"[1-9]?十[1-9]?", text):
        tens, ones = text.split("十")
        return (tens or "1") + (ones or "0")
    return text if len(text) == 1 and text.isascii() else None


def same_numbers(before, after):
    left, right = numbers(before), numbers(after)
    if len(left) == len(right):
        return left == right
    text, expected = (before, right) if len(left) < len(right) else (after, left)
    index = 0
    for match in re.finditer(COUNT_TOKEN, text, flags=re.I):
        if match[1]:
            if index < len(expected) and written_count(match[1]) == expected[index]:
                index += 1
        elif index < len(expected) and numbers(match[0])[0] == expected[index]:
            index += 1
        else:
            return False
    return index == len(expected)


def matching_measures(source, translated):
    return len(source) == len(translated) and all(
        same_numbers(a, b) for a, b in zip(source, translated)
    )


def readings(source, saved):
    # A prior version may have accepted changed units. Keep the saved text
    # available in the manager's editor while omitting it from public views.
    return {code: values for code, values in saved.items() if matching_measures(source, values)}


def unique_languages(pairs):
    result = {}
    for code, values in pairs:
        if code in result:
            raise ValueError
        result[code] = values
    return result


class MissingEnglish(ValueError):
    pass


def editor_data(page):
    return {
        "source": lines(page.doc),
        "language": page.doc["language"],
        "bundle": saved_bundle(page),
    }


def editor_bundle(raw, doc):
    """Bind the reply to the same ordered original used by the reading view."""
    payload = json.loads(raw, object_pairs_hook=unique_languages)
    if (
        not isinstance(payload, dict)
        or payload.get("language") != doc["language"]
        or not isinstance(payload.get("source"), list)
        or not isinstance(payload.get("bundle"), dict)
    ):
        raise ValueError
    source = payload["source"]
    current = lines(doc)
    # Open editors from before kitchen tools entered the translation list
    # still submit every other field in the old order. Match only that exact
    # schema. Keep the original wording wherever no translation was requested.
    if source != current and source not in prior_sources(doc):
        raise ValueError
    bundle = validate_lines(
        json.dumps(payload["bundle"], ensure_ascii=False),
        source,
        primary(doc["language"]),
        require_english=False,
    )
    if source != current:
        for code, values in bundle.items():
            mapped = dict(zip(source, values, strict=True))
            bundle[code] = [mapped.get(text, text) for text in current]
    return bundle


def editor_story(raw, doc, bundle):
    story = json.loads(raw).get("story")
    if story is None:
        return None
    if not isinstance(story, dict) or not isinstance(story.get("text"), str):
        raise ValueError
    values = validate_lines(
        json.dumps(story.get("bundle"), ensure_ascii=False),
        [story["text"]],
        primary(doc["language"]),
        require_english=False,
    )
    if not values.keys() <= bundle.keys():
        raise ValueError
    return story["text"], values, story.get("memory")


def needs_english(doc, bundle):
    return primary(doc["language"]) != "en" and "en" not in bundle


def validate_bundle(raw, doc, existing=None):
    return validate_lines(raw, lines(doc), primary(doc["language"]), existing)


def validate_lines(raw, source, original, existing=None, *, require_english=True):
    if len(raw) > 500000:
        raise ValueError
    # Accept a whole chat reply, including a code fence, but never choose
    # between multiple results or silently overwrite duplicate languages.
    start = raw.index("{")
    bundle, end = json.JSONDecoder(object_pairs_hook=unique_languages).raw_decode(raw, start)
    if "{" in raw[end:] or "}" in raw[end:]:
        raise ValueError
    if not isinstance(bundle, dict) or not 1 <= len(bundle) <= 12:
        raise ValueError
    if require_english and original != "en" and "en" not in bundle:
        raise MissingEnglish
    for language, values in bundle.items():
        if not re.fullmatch("[a-z]{2,3}", language) or original == language:
            raise ValueError
        if not isinstance(values, list) or len(values) != len(source):
            raise ValueError
        for text, translated in zip(source, values):
            if (
                not isinstance(translated, str)
                or not translated.strip()
                or "\x00" in translated
                or len(translated) > 40000
                or not same_numbers(text, translated)
            ):
                raise ValueError
    merged = {**(existing or {}), **bundle}
    encoded = json.dumps(merged, ensure_ascii=False)
    if len(merged) > 12 or len(encoded) > 500000:
        raise ValueError
    encoded.encode("utf-8")
    return merged


def family_lines(page, target):
    translated = saved_bundle(page).get(target)
    if translated:
        source = lines(page.doc)
        if matching_measures(source, translated):
            return dict(zip(source, translated))
    return {}


def prepare(page, request, *, display=None):
    page.target = display or preferred(request)
    page.localized = {}
    if page.approved and page.book.public and not page.book.hidden:
        page.localized = family_lines(page, page.target)
    return page
