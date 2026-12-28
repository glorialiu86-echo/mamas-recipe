"""Convert a document or a complete pasted assistant reply into a private preview."""

import hashlib
import json
import re
from uuid import UUID, uuid4

from django.conf import settings
from django.core import signing
from jsonschema import ValidationError

from . import interview_v2, measures, places, protocol, recorder
from .forms import fields, initial
from .locales import LANGUAGES, READING
from .templatetags.words import language_name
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


def instructions(r):
    suffix = "-zh" if r.LANGUAGE_CODE.startswith("zh") else ""

    def read(name):
        return (settings.BASE_DIR / "static" / f"{name}{suffix}.txt").read_text(
            encoding="utf-8-sig"
        )

    prompt, export = read("interview"), read("export")
    # Only use static locale data. The chat UI locale says nothing about the cook.
    lang = r.LANGUAGE_CODE
    if lang in READING["Organize recipe"]:
        name = dict(LANGUAGES)[lang]
        opening = READING["Interview me in my selected language."][lang]
        prompt = (
            opening
            + "\n\n"
            + prompt.replace(
                "Speak my language.",
                f"Use {name} ({lang}) from your first question unless I request another language. "
                "Preserve the cook’s own words in their original language.",
            )
        )
        for label in (
            "Organize recipe",
            "Step photo",
            "Measurement photo",
        ):
            prompt = prompt.replace(f"“{label}”", f"“{READING[label][lang]}”")
        export = (
            f"My interface language is {name} ({lang}). "
            "Do not translate the recipe or change protocol keys.\n\n" + export
        )
    family = getattr(r.user, "family", None)
    if family and family.nickname:
        nickname = json.dumps(family.nickname, ensure_ascii=False)
        details = [t(f"我的昵称是{nickname}", f"My nickname is {nickname}")]
        if family.gender:
            gender = dict(recorder.gender_choices())[family.gender]
            details.append(t(f"性别为{gender}", f"gender: {gender}"))
        if family.birth_decade:
            decade = dict(recorder.decade_choices())[family.birth_decade]
            details.append(t(f"出生年代为{decade}", f"birth decade: {decade}"))
        profile = t("我是这次的记录者，", "I am recording this recipe. ")
        profile += t("，", ", ").join(details) + t("。", ".")
        prompt = profile + "\n\n" + prompt
    if r.path in ("/start/", "/record/"):
        # A fresh interview can return in any browser. Never copy a draft path or query.
        link = r.build_absolute_uri("/start/#export-copy")
        if suffix == "-zh":
            prompt = prompt.replace("https://mamasrecipe.fans/start/#export-copy", link)
        else:
            reminder = (
                "When I pause or ask to save a draft, only tell me in my language: “Not saved yet. "
                "Switch back to the original page, tap 02 and paste the instructions here. "
                "Save on the site after import. Closed the page? Copy this address into your browser.” "
                "Show this address in a plain text code block."
            )
            prompt += f"\n{reminder}\n{link}"
    return dict(prompt=prompt, export_prompt=export, max_bytes=MAX_BYTES)


def feedback(r, context, error):
    if "preview" in r.POST:
        message = t(
            "这份预览已失效。请重新粘贴或选择文件。",
            "This preview is no longer valid. Paste or select the document again.",
        )
    elif bool(r.POST.get("raw", "").strip()) == bool(r.FILES.get("document")):
        message = t(
            "请粘贴一份回复，或选择一个文件，二选一。",
            "Paste one reply or choose one file, but not both.",
        )
    elif (r.FILES.get("document") and r.FILES["document"].size > MAX_BYTES) or len(
        r.POST.get("raw", "").encode()
    ) > MAX_BYTES:
        message = t(
            "这份记录超过了 500 KB。请只带回最后的文字草稿，照片可以单独添加。",
            "This exceeds 500 KB. Bring back only the final text draft. Add photos separately.",
        )
    else:
        message = t(
            "还没读到完整记录。把下面的修正指令贴回原对话，请它重新整理。",
            "We couldn't read the full draft. Paste the correction request below into your original conversation.",
        )
        context["repair"] = "\n".join(
            [
                t(
                    "上次导入失败。请只修正格式，保留已有内容。校验提示如下。",
                    "The last import failed. Correct only the format and preserve the supplied facts. Validation feedback follows.",
                ),
                repair_hint(error),
                context["export_prompt"],
            ]
        )
    return message


def repair_hint(error):
    # Never echo model output, exception messages or arbitrary property names.
    if isinstance(error, json.JSONDecodeError):
        return t(
            "第 {line} 行第 {column} 列附近格式不完整。检查引号、逗号和括号，补齐结尾。",
            "Invalid JSON near line {line}, column {column}. Check quoting, commas and closing brackets.",
        ).format(line=error.lineno, column=error.colno)
    if isinstance(error, UnicodeError):
        return t("请用 UTF-8 纯文本重新输出。", "Return plain UTF-8 text.")
    if isinstance(error, protocol.FieldError):
        return error.hint
    if isinstance(error, ValidationError):
        node = protocol.intake
        if error.absolute_path and error.absolute_path[0] in interview_v2.SCHEMA["properties"]:
            node = interview_v2.SCHEMA
        path = ""
        for key in error.absolute_path:
            if isinstance(key, int):
                path += f"[{key}]"
                node = node["items"]
            elif key in node.get("properties", {}):
                path += ("." if path else "") + key
                node = node["properties"][key]
            else:
                break
        rule = error.validator
        if rule == "additionalProperties":
            hint = t("删除协议外的字段", "Remove unsupported fields")
        elif rule == "required":
            hint = t("检查必需字段", "Check required keys") + " " + ", ".join(node["required"])
        elif rule in ("maxLength", "maxItems", "minLength", "enum", "type", "pattern"):
            hint = t("请遵守字段限制", "Apply this field constraint") + f" {rule}={node[rule]}"
        else:
            hint = t("按协议修正结构", "Check structure against the schema")
        return f"{path or ('JSON' if error.schema is interview_v2.SCHEMA else 'mama/1')} · {hint}"
    return t(
        "未找到完整文档，请重新输出一个完整对象。", "Missing document. Return one complete object."
    )


def distinct(pairs):
    obj = {}
    for k, v in pairs:
        if k in obj:
            raise protocol.FieldError(t("JSON 含重复字段，请每项只写一次。", "Duplicate JSON keys"))
        obj[k] = v
    return obj


def one_object(raw):
    # One unambiguous document. Never repair malformed model output by guessing.
    start = raw.index("{")
    obj, end = json.JSONDecoder(object_pairs_hook=distinct).raw_decode(raw, start)
    if raw[:start].rstrip().endswith("[") or "{" in raw[end:] or "}" in raw[end:]:
        raise protocol.FieldError(t("请只提供一个 JSON 对象。", "Return only one document"))
    return obj


def unpack(raw, *, editing=False, previous=None):
    obj = one_object(raw)
    if not editing and "recipe" not in obj and "format" not in obj:
        normalized = {**blank(), **interview_v2.unpack(obj, previous)}
        return prepared(normalized)
    if obj.keys() & interview_v2.SCHEMA["properties"].keys():
        raise protocol.FieldError(
            t(
                "请只提交一种格式，不要混合 recipe 包装和新版字段。",
                "Do not mix a recipe wrapper or format with flat interview fields.",
            )
        )
    if obj.get("format", "mama/1") != "mama/1":
        raise protocol.FieldError("format must be mama/1")
    doc = obj.get("recipe")
    if not isinstance(doc, dict) or (not doc and not editing):
        raise protocol.FieldError("recipe must be a nonempty object")
    if set(obj) - set(protocol.schema["properties"]):
        raise protocol.FieldError("Only format and recipe at top level")
    doc.pop("pride", None)
    doc = {k: v for k, v in doc.items() if v is not None}
    for key in ("unknown", "cues", "tools", "conditions", "storage", "substitutes"):
        if isinstance(doc.get(key), list) and all(isinstance(v, str) for v in doc[key]):
            doc[key] = "\n".join(doc[key])
    if "ingredients" in doc:
        if not isinstance(doc["ingredients"], list):
            raise protocol.FieldError("recipe.ingredients must be an array")
        items = []
        for i, item in enumerate(doc["ingredients"]):
            if isinstance(item, str):
                item = {"name": item}
            if not isinstance(item, dict):
                raise protocol.FieldError(f"recipe.ingredients[{i}] must be an object")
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
    if not editing and not any(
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
            "tools",
            "conditions",
            "notes",
            "relation",
        )
    ):
        raise protocol.FieldError(
            "recipe needs a dish, cook, memory, ingredient, step, cue, condition or open question"
        )
    if normalized["language"] and not re.fullmatch(
        r"[A-Za-z]{2,8}(-[A-Za-z0-9]{1,8})*", normalized["language"]
    ):
        raise protocol.FieldError("recipe.language must be a valid language tag")
    rendered = initial(normalized)
    for field, limit in (("ingredients", 5000), ("steps", 10000)):
        if len(rendered[field]) > limit:
            raise protocol.FieldError(f"recipe.{field} · maximum {limit} characters total")
    return prepared(normalized)


def prepared(normalized):
    try:
        places.apply(normalized)
    except ValueError as error:
        raise protocol.FieldError(str(error)) from error
    json.dumps(normalized, ensure_ascii=False).encode()
    return normalized


def blank():
    return {**dict.fromkeys(fields, ""), "ingredients": [], "steps": [], "no_region": False}


def edited(request, original):
    # The signed preview still binds the account, path, revision and receipt.
    # Browser edits are a fresh, untrusted interview, never publication metadata.
    raw = request.POST.get("edited_recipe")
    if raw is None:
        if original == blank():
            raise ValueError
        # A v2 preview may exceed the save limits. Validate even without browser edits.
        return unpack(json.dumps({"recipe": original}), editing=True)
    if len(raw.encode()) > MAX_BYTES or "\x00" in raw:
        raise ValueError
    return unpack(raw, editing=True)


def device_copy(doc):
    """A fresh interview document, never a session token or a published export."""
    recipe = {
        key: value
        for key, value in doc.items()
        if key in protocol.intake["properties"]["recipe"]["properties"] and value
    }
    text = json.dumps(
        {"format": "mama/1", "recipe": recipe}, ensure_ascii=False, separators=(",", ":")
    )
    # Normalization can expand a compact reply. Never offer an unusable file.
    return text if len(text.encode()) <= MAX_BYTES else ""


def missing(d):
    checks = [
        ("cook", "家人署名", "Cook’s credit"),
        ("relation", "与我的关系", "Relationship to me"),
        ("country", "家庭传承地", "Family provenance"),
        ("language", "原话语言", "Original language"),
        ("pride", "骄傲宣言", "Pride line"),
        ("title", "菜名", "Dish"),
    ]
    gaps = [t(zh, en) for key, zh, en in checks if not (d.get(key) or "").strip()]
    if not any(row.get("name", "").strip() for row in d.get("ingredients", [])):
        gaps.append(t("食材", "Ingredients"))
    if not any(step.strip() for step in d.get("steps", [])):
        gaps.append(t("做法", "Steps"))
    return gaps


def seal(request, doc, base, *, path=None):
    return signing.dumps(
        [request.user.pk, path or request.path, base, doc, uuid4().hex],
        salt="recipe-preview",
        compress=True,
    )


def signed_preview(token):
    values = signing.loads(token, salt="recipe-preview", max_age=86400)
    if len(values) == 4:
        # A preview opened just before the upgrade still has a 24-hour lifetime.
        values.append(hashlib.sha256(token.encode()).hexdigest()[:32])
    return values


def open_preview(request):
    user, path, base, doc, submission = signed_preview(request.POST["preview"])
    if user != request.user.pk or request.path != path:
        raise signing.BadSignature
    return base, doc, UUID(submission)


# Keep the copyable continuation, its human preview and revision comparison
# on the same allowlist. New fields must be reviewed before leaving the site.
def interview_fields():
    return {
        "title": t("菜名", "Dish"),
        "cook": t("家人署名", "Cook’s credit"),
        "highlights": t("菜谱亮点", "Recipe highlights"),
        "relation": t("与大厨的关系", "Relationship"),
        "festivals": t("节日或主题", "Festivals or topics"),
        "language": t("原话语言", "Original language"),
        "country": t("家庭传承地", "Family provenance"),
        "region": t("省或州", "Region"),
        "no_region": t("当地没有对应的省或州", "No first-level region"),
        "city": t("城市", "City"),
        "ingredients": t("食材和用量", "Ingredients and amounts"),
        "steps": t("做法", "Steps"),
        "notes": t("补充说明", "Additional notes"),
        "cues": t("怎么判断", "What to look for"),
        "tools": t("工具", "Kitchen tools"),
        "conditions": t("制作条件", "Cooking conditions"),
        "yield_text": t("份量", "Yield"),
        "substitutes": t("替代材料", "Substitutions"),
        "storage": t("怎么保存", "Storage"),
        "unknown": t("下次想问", "Questions for next time"),
    }


def display_fact(key, value):
    if not value:
        return ""
    if key == "ingredients":
        return "\n".join(
            measures.describe(item)
            + (" · " + t("实测", "Measured") if item.get("basis") == "measured" else "")
            for item in value
        )
    if key == "highlights":
        return "\n".join(value)
    if key == "festivals":
        return ", ".join(value)
    if key == "steps":
        return "\n".join(f"{i}. {step}" for i, step in enumerate(value, 1))
    if key == "no_region":
        return t("是", "Yes")
    if key == "language":
        return language_name(value)
    if key == "country":
        return places.country(value)
    return value


METHOD_FIELDS = (
    "title",
    "ingredients",
    "steps",
    "notes",
    "cues",
    "tools",
    "conditions",
    "yield_text",
    "substitutes",
    "storage",
    "unknown",
)


def adaptation(doc, prompts):
    # Reference the technique only. The new family's credit, place and memories
    # must come from their interview. Attribution is attached by the server.
    facts = {key: doc[key] for key in METHOD_FIELDS if doc.get(key)}
    rule = t(
        "我们要记录我家版。另一家的公开做法仅供对照，不算我家的事实。先问我家怎么做、哪些沿用、哪里不同。直接记下我家说过或实际做的内容，包括沿用的做法。网站会单独保留出处。",
        "This is our family’s adaptation. The other family's public method is a reference, not evidence of what we did. Ask what we kept and changed. Record what we say or do directly, including any methods we kept. The site credits the source.",
    )
    prompts["prompt"] = (
        rule + "\n" + json.dumps(facts, ensure_ascii=False) + "\n\n" + prompts["prompt"]
    )
    prompts["export_prompt"] = (
        t(
            "整理我家版时，根据我家的讲述和实际操作整理，另一家的做法仅供参考。不复制原家庭的署名、宣言、地域或故事。",
            "Export our adaptation only. Use our own account and actions, including any methods we kept. Never copy the other cook’s credit, pride, location or stories.",
        )
        + "\n"
        + prompts["export_prompt"]
    )


def follow_up(doc, instructions):
    labels = interview_fields()
    facts = {k: doc[k] for k in labels if doc.get(k)}
    preface = t(
        "这次是接着上次聊。顺着这次补充往下聊，不重复问已经记下的内容。除非我明确更正或删除，保留旧版的全部事实、顺序、数量、单位和原话。等我贴入整理指令再合并。",
        "Continue our previous interview. Follow up on new details without asking about things already recorded. Preserve all earlier facts, order, quantities, units and wording unless explicitly corrected or removed. Wait for the export prompt before merging.",
    )
    note = json.dumps({"format": "mama/1", "recipe": facts}, ensure_ascii=False)
    return dict(
        previous_facts=[(labels[k], display_fact(k, v)) for k, v in facts.items()],
        follow_prompt=f"{preface}\n{note}\n\n{instructions}",
    )


def changes(before, after):
    return [
        (label, display_fact(key, before.get(key)), display_fact(key, after.get(key)))
        for key, label in interview_fields().items()
        if (before.get(key) or None) != (after.get(key) or None)
    ]
