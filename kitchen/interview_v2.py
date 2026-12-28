"""Flat external interview input. Internal recipes retain their richer fields."""

import re
from collections import Counter
from functools import lru_cache

from django.conf import locale
from jsonschema import Draft202012Validator

from . import measures, places, protocol
from .templatetags.words import say as t
from .vocabulary import split_tags

TEXT = {"type": "string"}
SCHEMA = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "title": "Mama’s Recipe interview v2",
    "type": "object",
    "minProperties": 1,
    "additionalProperties": False,
    "properties": {
        **dict.fromkeys(
            (
                "title",
                "cook",
                "relation",
                "country",
                "region",
                "city",
                "language",
                "notes",
                "conditions",
                "yield_text",
                "storage",
                "tools",
                "festivals",
                "memories",
            ),
            TEXT,
        ),
        "ingredients": {
            "type": "array",
            "items": protocol.record({"name": TEXT, "amount": TEXT}, ["name"]),
        },
        "steps": {"type": "array", "items": TEXT},
    },
}
validator = Draft202012Validator(SCHEMA)


def empty(value):
    return value is None or value in ([], {}) or isinstance(value, str) and not value.strip()


def clean(obj):
    doc = {k: v for k, v in obj.items() if k not in SCHEMA["properties"] or not empty(v)}
    for key in ("steps", "ingredients"):
        if key not in doc:
            continue
        rows = doc.pop(key)
        kept = []
        for row in rows if isinstance(rows, list) else [rows]:
            if empty(row):
                continue
            if key == "ingredients":
                if isinstance(row, str):
                    row = {"name": row}
                elif isinstance(row, dict):
                    row = {
                        k: v for k, v in row.items() if k not in ("name", "amount") or not empty(v)
                    }
                    if not row:
                        continue
            kept.append(row)
        if kept:
            doc[key] = kept
    if isinstance(doc.get("festivals"), str) and not split_tags(doc["festivals"]):
        doc.pop("festivals")
    if not doc:
        raise protocol.FieldError(t("没有可导入的内容。", "No content to import."))
    validator.validate(doc)
    if "festivals" in doc:
        doc["festivals"] = split_tags(doc["festivals"])
    return doc


def ingredient_key(row):
    return row["name"], row.get("original") or measures.reference(row)


def merge_rows(old, new, key):
    # Preserve old positions (including associated photos), matching each occurrence once.
    remaining = Counter(map(key, old))
    merged = list(old)
    for row in new:
        identity = key(row)
        if remaining[identity]:
            remaining[identity] -= 1
        else:
            merged.append(row)
    return merged


@lru_cache(maxsize=1)
def language_names():
    names = {}
    for code, info in locale.LANG_INFO.items():
        for key in ("name", "name_local"):
            if key in info:
                names[info[key].casefold()] = code.split("-")[0]
    for code, labels in zip(
        places.LANGS,
        (
            "中文 汉语 普通话 简体中文 繁体中文 中文普通话",
            "英语 英文",
            "西班牙语 西语",
            "意大利语",
            "法语 法文",
            "日语 日文",
            "葡萄牙语 葡语",
            "德语 德文",
            "韩语 韩文",
        ),
    ):
        names.update(dict.fromkeys(labels.split(), code))
    return names


def interview_language(value, doc):
    if value:
        if re.fullmatch(r"[A-Za-z]{2,3}(?:-[A-Za-z0-9]{1,8})*", value):
            return value.lower().split("-")[0]
        normalized = re.sub(r"[（）() ]", "", value).casefold()
        return language_names().get(normalized, "")
    # Only use the recipe text, never the interface or the family's location.
    text = " ".join([*doc.get("steps", []), doc.get("notes", ""), doc.get("memories", "")])
    if len(re.findall(r"[ぁ-ゖァ-ヺ]", text)) >= 4:
        return "ja"
    if len(re.findall(r"[가-힣]", text)) >= 6:
        return "ko"
    han = len(re.findall(r"[一-鿿]", text))
    if han >= 10 and han > len(text) / 2 and re.search(r"[的了把锅鍋这這]", text):
        return "zh"
    return ""


def family_fields(doc, previous):
    value = doc.pop("language", "").strip()
    if value or not previous.get("language"):
        lang = interview_language(value, doc)
        if lang:
            doc["language"] = lang
    nation = doc.pop("country", "").strip()
    region = doc.pop("region", "").strip()
    code = places.country_code(nation) if nation else previous.get("country", "")
    if region and not (code or nation):
        candidates = [c for c in places.COUNTRIES if places.resolve(c, region)]
        if len(candidates) == 1:
            code = candidates[0]
    if code:
        doc["country"] = code
        if previous.get("country") and code != previous["country"]:
            doc.setdefault("city", "")
            doc.update(region="", no_region=False)
        if region and places.resolve(code, region):
            doc.update(region=region, no_region=False)
        # Check the effective location, including fields inherited on a follow-up.
        # A story-only update must leave the existing location alone.
        if nation or region or "city" in doc:
            area = doc.get("region", previous.get("region", ""))
            city = doc.get("city", previous.get("city", ""))
            if places.city_conflicts(code, area, city):
                prior = previous.get("city", "")
                if code == previous.get("country") and not places.city_conflicts(code, area, prior):
                    doc["city"] = prior
                else:
                    doc["city"] = ""


def unpack(obj, previous):
    doc = clean(obj)
    family_fields(doc, previous or {})
    if "memories" in doc:
        doc["memories"] = [{"kind": "story", "text": doc["memories"]}]
    if "ingredients" in doc:
        doc["ingredients"] = [
            {
                "name": row["name"],
                "amount": "",
                "unit": "",
                **({"original": row["amount"]} if "amount" in row else {}),
            }
            for row in doc["ingredients"]
        ]
    if not previous:
        return doc
    # Carry only recipe facts. Stories have their own book-level visibility and revision.
    prior = {k: v for k, v in previous.items() if k in protocol.doc and k not in ("story", "pride")}
    for field, key in (("ingredients", ingredient_key), ("steps", str)):
        if field in doc:
            doc[field] = merge_rows(prior.get(field, []), doc[field], key)
    return {**prior, **doc}
