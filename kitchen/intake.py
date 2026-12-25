"""Convert a document or a complete pasted assistant reply into a private preview."""

import json
import re

from django.core import signing
from django_countries import countries

from . import protocol
from .forms import fields, initial
from .templatetags.words import say as t

MAX_BYTES = 500_000


def read_input(request):
    upload = request.FILES.get("document")
    raw = request.POST.get("raw", "").strip()
    if upload:
        if raw or upload.size > MAX_BYTES:
            raise ValueError
        raw = upload.read().decode("utf-8-sig")
    if len(raw.encode()) > MAX_BYTES or not raw or "\x00" in raw:
        raise ValueError
    return raw.lstrip("\ufeff").strip()


def distinct(pairs):
    obj = {}
    for k, v in pairs:
        if k in obj:
            raise ValueError
        obj[k] = v
    return obj


def unpack(raw):
    # One unambiguous document. Never repair malformed model output by guessing.
    start = raw.index("{")
    obj, end = json.JSONDecoder(object_pairs_hook=distinct).raw_decode(raw, start)
    if "{" in raw[end:] or "}" in raw[end:] or not isinstance(obj, dict):
        raise ValueError
    if obj.get("format", "mama/1") != "mama/1":
        raise ValueError
    doc = obj.get("recipe")
    if not isinstance(doc, dict) or not doc:
        raise ValueError
    if set(obj) - set(protocol.schema["properties"]):
        raise ValueError
    doc.pop("pride", None)
    doc = {k: v for k, v in doc.items() if v is not None}
    if isinstance(doc.get("unknown"), list):
        doc["unknown"] = "\n".join(doc["unknown"])
    for key in ("cues", "conditions", "storage", "substitutes"):
        if isinstance(doc.get(key), list):
            doc[key] = "\n".join(doc[key])
    if "ingredients" in doc:
        if not isinstance(doc["ingredients"], list):
            raise ValueError
        items = []
        for item in doc["ingredients"]:
            if isinstance(item, str):
                item = {"name": item}
            if not isinstance(item, dict):
                raise ValueError
            if not any(item.values()):
                continue
            items.append({"amount": "", "unit": "", **item})
        doc["ingredients"] = items
    protocol.parse(json.dumps({"format": "mama/1", "recipe": doc}), interview=True)
    normalized = {
        **dict.fromkeys(fields, ""),
        "ingredients": [],
        "steps": [],
        "no_region": False,
        **doc,
    }
    if not any(
        normalized.get(k)
        for k in (
            "title",
            "cook",
            "story",
            "memories",
            "ingredients",
            "steps",
            "unknown",
            "cues",
            "conditions",
        )
    ):
        raise ValueError
    if normalized["country"]:
        code = normalized["country"].upper()
        if code not in dict(countries):
            raise ValueError
        normalized["country"] = code
    if normalized["no_region"] and normalized["region"]:
        raise ValueError
    if normalized["language"] and not re.fullmatch(
        r"[A-Za-z]{2,8}(-[A-Za-z0-9]{1,8})*", normalized["language"]
    ):
        raise ValueError
    if len(initial(normalized)["ingredients"]) > 5000 or len(initial(normalized)["steps"]) > 10000:
        raise ValueError
    json.dumps(normalized, ensure_ascii=False).encode()
    return normalized


def missing(d):
    checks = [
        ("title", "菜名", "dish name"),
        ("cook", "家人署名", "cook’s name"),
        ("language", "原话语言", "language"),
        ("country", "来源国家或地区", "country of origin"),
        ("ingredients", "食材", "ingredients"),
        ("steps", "动作顺序", "steps"),
        ("cues", "怎么判断", "sensory cues"),
        ("conditions", "烹饪条件", "conditions"),
    ]
    gaps = [t(zh, en) for k, zh, en in checks if not d.get(k)]
    if not (d.get("region") or d.get("no_region")):
        gaps.append(t("省或州", "first-level region"))
    return gaps


def seal(request, doc, base):
    return signing.dumps(
        [request.user.pk, request.path, base, doc], salt="recipe-preview", compress=True
    )


def open_preview(request):
    user, path, base, doc = signing.loads(
        request.POST["preview"], salt="recipe-preview", max_age=86400
    )
    if user != request.user.pk or request.path != path:
        raise signing.BadSignature
    return base, doc
