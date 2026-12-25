"""Lookup only. Unmapped localities may use installed browser translation."""

import gettext
import re
from functools import lru_cache

import pycountry

from .locales import LANGUAGES
from .vocabulary import normalize


@lru_cache
def names(lang):
    return gettext.translation(
        "iso3166-2",
        pycountry.LOCALES_DIR,
        [{"zh": "zh_CN", "pt": "pt_BR"}.get(lang, lang)],
        fallback=True,
    ).gettext


def short(name, country):
    if country == "CN":
        return re.sub(r"省$|市$| (?:Shi|Sheng)$", "", name)
    return name


@lru_cache(maxsize=256)
def subdivisions(country):
    result = {}
    for unit in sorted(
        pycountry.subdivisions.get(country_code=country) or [], key=lambda x: x.code
    ):
        for value in [unit.name, unit.code] + [names(lang[:2])(unit.name) for lang, _ in LANGUAGES]:
            result.setdefault(normalize(short(value, country)), unit.name)
    return result


def region(country, value, target):
    if not value or not country:
        return ""
    original = subdivisions(country).get(normalize(short(value, country)))
    if original:
        return short(names(target)(original), country)
    return ""
