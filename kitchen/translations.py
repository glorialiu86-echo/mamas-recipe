"""Keep translations separate from the family's original words."""

import json
import re

from django.conf import settings
from django.utils.translation.trans_real import parse_accept_lang_header


def primary(code):
    return code.split("-")[0].lower()


def preferred(request):
    # Use the negotiated UI language when it is one of the visitor's choices.
    # For an unsupported-only list, retain the first choice for family-provided
    # translations and personal requests. Never queue work for unsupported targets.
    supported = {primary(code) for code, _ in settings.LANGUAGES}
    chosen = request.COOKIES.get(settings.LANGUAGE_COOKIE_NAME, "")
    if primary(chosen) in supported:
        return primary(chosen)
    fallback = None
    for lang, weight in parse_accept_lang_header(request.headers.get("Accept-Language", "")):
        if not weight or not re.fullmatch("[a-z]{2,3}", primary(lang)):
            continue
        code = primary(lang)
        if code in supported:
            return code
        fallback = fallback or code
    return fallback or primary(request.LANGUAGE_CODE)


def origin(doc):
    from . import places

    code, area = places.canonical(doc.get("country", ""), doc.get("region", ""))
    return {"country": code, "region": area}


def lines(doc):
    texts = [
        doc.get(k)
        for k in (
            "title",
            "pride",
            "cues",
            "conditions",
            "substitutes",
            "storage",
            "unknown",
        )
    ]
    texts += [i["name"] for i in doc["ingredients"]] + doc["steps"]
    texts += doc.get("highlights", [])
    texts += [i.get("original") for i in doc["ingredients"]]
    return list(dict.fromkeys(filter(None, texts)))


def numbers(text):
    # Keep this aligned with sameNumbers in album.js. This detects common
    # token changes, not the meaning of natural-language instructions.
    tokens = re.findall(
        r"[+−-]?(?:\d+(?:[.,/:⁄／：．，]\d+)*|[¼½¾⅐-⅞])"
        r"(?:[ \t\u00a0\u202f\u3000]*(?:°[ \t\u00a0\u202f\u3000]*[CF]|℃|℉|%|‰|"
        r"(?:kg|mg|g|ml|l|tsp|tbsp|oz|lb)(?![a-z])))?",
        text,
        flags=re.I,
    )
    return [re.sub(r"[ \t\u00a0\u202f\u3000]", "", token) for token in tokens]


def matching_measures(source, translated):
    return len(source) == len(translated) and all(
        numbers(a) == numbers(b) for a, b in zip(source, translated)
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


def validate_bundle(raw, doc, existing=None):
    return validate_lines(raw, lines(doc), primary(doc["language"]), existing)


def validate_lines(raw, source, original, existing=None):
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
    if original != "en" and "en" not in bundle:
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
                or numbers(text) != numbers(translated)
            ):
                raise ValueError
    merged = {**(existing or {}), **bundle}
    encoded = json.dumps(merged, ensure_ascii=False)
    if len(merged) > 12 or len(encoded) > 500000:
        raise ValueError
    encoded.encode("utf-8")
    return merged


def family_lines(page, target):
    translated = page.translations.get(target)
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
