"""Keep translations separate from the family's original words."""

import json
import re

from django.utils.translation.trans_real import parse_accept_lang_header


def primary(code):
    return code.split("-")[0].lower()


def preferred(request):
    chosen = request.COOKIES.get("django_language")
    if chosen:
        return primary(chosen)
    for lang, weight in parse_accept_lang_header(request.headers.get("Accept-Language", "")):
        if weight and lang != "*":
            return primary(lang)
    return primary(request.LANGUAGE_CODE)


def lines(doc):
    texts = [
        doc.get(k)
        for k in (
            "title",
            "pride",
            "story",
            "cues",
            "conditions",
            "substitutes",
            "storage",
            "unknown",
        )
    ]
    texts += [i["name"] for i in doc["ingredients"]] + doc["steps"]
    return list(dict.fromkeys(filter(None, texts)))


def numbers(text):
    return re.findall(r"\d+(?:[.,]\d+)?", text)


def validate_bundle(raw, doc):
    if len(raw) > 500000:
        raise ValueError
    bundle = json.loads(raw)
    if not isinstance(bundle, dict) or not 1 <= len(bundle) <= 12:
        raise ValueError
    source = lines(doc)
    for language, values in bundle.items():
        if not re.fullmatch("[a-z]{2,3}", language) or primary(doc["language"]) == language:
            raise ValueError
        if not isinstance(values, list) or len(values) != len(source):
            raise ValueError
        for text, translated in zip(source, values):
            if (
                not isinstance(translated, str)
                or not translated.strip()
                or len(translated) > 40000
                or numbers(text) != numbers(translated)
            ):
                raise ValueError
    return bundle


def prepare(page, request):
    page.target = preferred(request)
    page.localized = {}
    if page.approved and page.book.public and not page.book.hidden:
        translated = page.translations.get(page.target)
        if translated:
            page.localized = dict(zip(lines(page.doc), translated))
    return page
