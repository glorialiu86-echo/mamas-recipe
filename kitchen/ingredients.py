"""Ingredient policy, independent of titles, family stories, appearance and audience."""

import re
import unicodedata
from enum import IntEnum

from . import translations, vocabulary
from .templatetags.words import say as t


class Rule(IntEnum):
    OK = 0
    CHECK = 1
    PRIVATE = 2
    REJECT = 3


# Edit equivalents here. Match ingredient phrases, never generic animal substrings.
HUMAN = re.compile(
    r"人体组织|人體組織|人类组织|人類組織|人(?:体|體|类|類)?(?:肌肉|皮肤|皮膚|器官|血液|胎盘|胎盤|内脏|內臟|心脏|心臟|肝脏|肝臟|骨髓|脑组织|腦組織)"
    r"|人(?:类|類|体|體)?(?:的)?肉(?!桂)|^人(?:血|皮|骨|肝|脑|腦|肺|肾|腎|心|手指)$|人(?:体|體|类|類)(?:血|皮|骨|肝|脑|腦|肺|肾|腎|心|手指)"
    r"|\bhuman (?:body )?(?:flesh|meat|tissues?|organs?|skin|blood|bones?|placenta|heart|liver|brain|muscle|kidney|fat)\b"
    r"|\b(?:carne humana|carne umana|chair humaine|menschenfleisch|tejido humano|tissu humain|tessuto umano|tecido humano)\b|人間の肉|인육"
)
ANIMAL = re.compile(
    r"(?:狗|犬|猫|貓)(?:的|の)?(?:肉|腿|肝|肾|腎|血|骨|排骨|心脏|心臟|内脏|內臟)"
    r"|\b(?:dog|cat|canine|feline) ?(?:meat|flesh|liver|blood|bones?|organs?)\b"
    r"|\b(?:(?:carne|viande) (?:de |di |do |da )?(?:perro|gato|chien|chat|cane|gatto|cao|cachorro)|hundefleisch|katzenfleisch)\b"
    r"|개고기|고양이 ?고기|ネコ肉|イヌ肉"
)
UNCLEAR = re.compile(
    r"^(?:猫|貓|犬|狗|猫咪|狗狗|小狗|小猫|cat|dog|perro|gato|chat|chien|cane|gatto|hund|katze|개|고양이|犬用肉|猫用肉|宠物肉|香肉|地羊|肉类不明)$"
    r"|^(?:狗狗|猫咪|貓咪|小狗|小猫|小貓|猫|貓|犬|狗)(?:的|吃的|用)?肉(?:饼|餅|泥|条|條|罐头|罐頭|粮|糧|包|棒)$"
)
QUALIFIER = re.compile(
    r"仿制?|不要|不加|不放|不用|禁止|不使用|不采用|不能|勿|造型|模具|形状|形狀|模型|装饰|不含|人造|素食|^素|替代|\b(?:not|no|never|shaped|fake|mock|vegan|imitation|without|substitute|free)\b"
)
# Only an action and its direct object count as a signal outside the ingredient table.
ACTION = re.compile(
    r"(?:加入|放入|倒入|选用|使用|切入|取用|添加|放进|下入|^将|^把|\badd |\buse )\s*(?:适量|少许|一些|the )?\s*$"
)


def normalized(raw):
    value = vocabulary.normalize("".join(c for c in raw if unicodedata.category(c) != "Cf"))
    value = re.sub(r"(?<=[一-鿿]) +(?=[一-鿿])", "", value)
    # A hot dog is a food name. Keep checking other ingredients in a mixed line.
    return re.sub(r"热狗|熱狗|\bhot ?dogs?\b", " ", value).strip()


def name_rule(raw):
    # Scope qualifications to one component, not a whole list in one row.
    return max(
        component_rule(normalized(part)) for part in re.split(r"[,，、;；+与和/]|\band\b", raw)
    )


def component_rule(value):
    if HUMAN.search(value):
        return Rule.CHECK if QUALIFIER.search(value) else Rule.REJECT
    if ANIMAL.search(value):
        if QUALIFIER.search(value) or UNCLEAR.search(value):
            return Rule.CHECK
        return Rule.PRIVATE
    return Rule.CHECK if UNCLEAR.search(value) else Rule.OK


def assess(doc, versions=None):
    names = [row["name"] for row in doc.get("ingredients", []) if row.get("name")]
    steps = list(doc.get("steps", []))
    if versions:
        source = translations.lines(doc)
        for lines in versions.values():
            translated = dict(zip(source, lines))
            names.extend(translated.get(row["name"], "") for row in doc["ingredients"])
            steps.extend(translated.get(s, "") for s in doc["steps"])
    result = max((name_rule(name) for name in names), default=Rule.OK)
    for step in steps:
        text = normalized(step)
        for pattern in (HUMAN, ANIMAL):
            for match in pattern.finditer(text):
                if (
                    ACTION.search(text[max(0, match.start() - 22) : match.start()])
                    and not QUALIFIER.search(text[max(0, match.start() - 12) : match.end() + 6])
                    and not UNCLEAR.search(text[match.start() :])
                ):
                    result = max(result, Rule.REJECT if pattern is HUMAN else Rule.PRIVATE)
                else:
                    result = max(result, Rule.CHECK)
    return result


def notice(rule):
    if rule == Rule.REJECT:
        return t(
            "不支持将人体组织作为食材，私人记录也无法保存。",
            "Recipes using human tissue cannot be saved, even privately.",
        )
    if rule == Rule.PRIVATE:
        return t(
            "Mama’s Recipe 不支持公开发布使用猫肉或狗肉作为食材的食谱。你可以选择保留为私人记录。",
            "Mama’s Recipe does not publish recipes using cat or dog meat. You can keep this recipe private.",
        )
    if rule == Rule.CHECK:
        return t(
            "请核对实际食材。我确认未使用猫肉、狗肉或人体组织。",
            "Check the actual ingredients. I confirm no cat meat, dog meat or human tissue was used.",
        )
    return ""


def muted(books, choices):
    if not choices:
        return books
    from . import search
    from .models import SearchTag

    words = set()
    for choice in choices:
        key = vocabulary.normalize(choice)
        if key:
            words.update(search.aliases().get(key, {}).get("ingredient", [key]))
    # Expand broad preferences in one direction. A liver preference must not hide all pork.
    for group, cuts in [
        ("猪肉", "五花肉|猪里脊|豬里脊|猪肝|豬肝|猪蹄|猪排|猪肉馅|豚バラ"),
        ("牛肉", "牛腩|牛排|牛柳|牛腱|牛肝|牛肚|牛舌|牛尾|牛肉馅"),
        (
            "内脏",
            "猪肝|豬肝|牛肝|鸡肝|雞肝|猪肚|牛肚|肥肠|肥腸|鸡胗|雞胗|猪心|鸡心|liver|tripe|giblets|gizzard",
        ),
    ]:
        if group in words:
            words.update(cuts.split("|"))
    if not words:
        return books
    matches = SearchTag.objects.filter(search.contains(words, whole=True), kind="ingredient")
    return books.exclude(pk__in=matches.values("page__book_id"))
