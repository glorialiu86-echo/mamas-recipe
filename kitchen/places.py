"""Controlled family provenance. Never infer where a dish was invented."""

import gettext
import json
import re
from functools import lru_cache
from pathlib import Path

import pycountry
from django.http import JsonResponse
from django.utils.translation import get_language, override
from django.views.decorators.http import require_safe
from django_countries import countries

from .locales import LANGUAGES

COUNTRIES = json.loads(Path(__file__).with_name("countries_zh.json").read_text())
LANGS = tuple(k[:2] for k, _ in LANGUAGES)
# These are province-level options only. Alternate codes are input aliases, never choices.
SPECIAL = {
    "TW": "中国台湾省|Taiwan Province of China|Provincia de Taiwán de China|Provincia di Taiwan della Cina|Province chinoise de Taiwan|中国台湾省|Província de Taiwan da China|Provinz Taiwan, China|중국 타이완성",
    "HK": "香港特别行政区|Hong Kong SAR|RAE de Hong Kong|RAS di Hong Kong|RAS de Hong Kong|香港特別行政区|RAE de Hong Kong|Sonderverwaltungsregion Hongkong|홍콩 특별행정구",
    "MO": "澳门特别行政区|Macao SAR|RAE de Macao|RAS di Macao|RAS de Macao|マカオ特別行政区|RAE de Macau|Sonderverwaltungsregion Macau|마카오 특별행정구",
}
# CLDR 49, common/subdivisions, adapted for our controlled names.
# Order follows LANGS (zh en es it fr ja pt de ko). See CLDR-LICENSE.txt.
PROVINCE_LABELS = {
    **SPECIAL,
    "AH": "安徽省|Anhui|Anhui|Anhui|Anhui|安徽省|Anhui|Anhui|안후이성",
    "BJ": "北京市|Beijing|Pekín|Pechino|Pékin|北京市|Pequim|Peking|베이징시",
    "CQ": "重庆市|Chongqing|Chongqing|Chongqing|Chongqing|重慶市|Chongqing|Chongqing|충칭시",
    "FJ": "福建省|Fujian|Fujian|Fujian|Fujian|福建省|Fujian|Fujian|푸젠성",
    "GD": "广东省|Guangdong|Guangdong|Guangdong|Guangdong|広東省|Guangdong|Guangdong|광둥성",
    "GS": "甘肃省|Gansu|Gansu|Gansu|Gansu|甘粛省|Gansu|Gansu|간쑤성",
    "GX": "广西壮族自治区|Guangxi|Guangxi|Guangxi|Guangxi|広西チワン族自治区|Guangxi|Guangxi|광시 좡족 자치구",
    "GZ": "贵州省|Guizhou|Guizhou|Guizhou|Guizhou|貴州省|Guizhou|Guizhou|구이저우성",
    "HA": "河南省|Henan|Henan|Henan|Henan|河南省|Henan|Henan|허난성",
    "HB": "湖北省|Hubei|Hubei|Hubei|Hubei|湖北省|Hubei|Hubei|후베이성",
    "HE": "河北省|Hebei|Hebei|Hebei|Hebei|河北省|Hebei|Hebei|허베이성",
    "HI": "海南省|Hainan|Hainan|Hainan|Hainan|海南省|Hainan|Hainan|하이난성",
    "HL": "黑龙江省|Heilongjiang|Heilongjiang|Heilongjiang|Heilongjiang|黒竜江省|Heilongjiang|Heilongjiang|헤이룽장성",
    "HN": "湖南省|Hunan|Hunan|Hunan|Hunan|湖南省|Hunan|Hunan|후난성",
    "JL": "吉林省|Jilin|Jilin|Jilin|Jilin|吉林省|Jilin|Jilin|지린성",
    "JS": "江苏省|Jiangsu|Jiangsu|Jiangsu|Jiangsu|江蘇省|Jiangsu|Jiangsu|장쑤성",
    "JX": "江西省|Jiangxi|Jiangxi|Jiangxi|Jiangxi|江西省|Jiangxi|Jiangxi|장시성",
    "LN": "辽宁省|Liaoning|Liaoning|Liaoning|Liaoning|遼寧省|Liaoning|Liaoning|랴오닝성",
    "NM": "内蒙古自治区|Inner Mongolia|Mongolia Interior|Mongolia Interna|Mongolie-Intérieure|内モンゴル自治区|Mongólia Interior|Innere Mongolei|내몽골 자치구",
    "NX": "宁夏回族自治区|Ningxia|Ningxia|Ningxia|Ningxia|寧夏回族自治区|Ningxia|Ningxia|닝샤 후이족 자치구",
    "QH": "青海省|Qinghai|Qinghai|Qinghai|Qinghai|青海省|Qinghai|Qinghai|칭하이성",
    "SC": "四川省|Sichuan|Sichuan|Sichuan|Sichuan|四川省|Sichuan|Sichuan|쓰촨성",
    "SD": "山东省|Shandong|Shandong|Shandong|Shandong|山東省|Shandong|Shandong|산둥성",
    "SH": "上海市|Shanghai|Shanghái|Shanghai|Shanghai|上海市|Xangai|Shanghai|상하이시",
    "SN": "陕西省|Shaanxi|Shaanxi|Shaanxi|Shaanxi|陝西省|Shaanxi|Shaanxi|산시(陝西)성",
    "SX": "山西省|Shanxi|Shanxi|Shanxi|Shanxi|山西省|Shanxi|Shanxi|산시(山西)성",
    "TJ": "天津市|Tianjin|Tianjin|Tianjin|Tianjin|天津市|Tianjin|Tianjin|톈진시",
    "XJ": "新疆维吾尔自治区|Xinjiang|Xinjiang|Xinjiang|Xinjiang|新疆ウイグル自治区|Xinjiang|Xinjiang|신장 위구르 자치구",
    "XZ": "西藏自治区|Xizang|Xizang|Xizang|Xizang|西蔵自治区|Xizang|Xizang|시짱 자치구",
    "YN": "云南省|Yunnan|Yunnan|Yunnan|Yunnan|雲南省|Yunnan|Yunnan|윈난성",
    "ZJ": "浙江省|Zhejiang|Zhejiang|Zhejiang|Zhejiang|浙江省|Zhejiang|Zhejiang|저장성",
}
# Two-digit prefixes of the six-digit province codes. Aliases never appear as options.
PROVINCES = dict(
    pair.split(":")
    for pair in (
        "BJ:11 TJ:12 HE:13 SX:14 NM:15 LN:21 JL:22 HL:23 SH:31 JS:32 ZJ:33 AH:34 FJ:35 "
        "JX:36 SD:37 HA:41 HB:42 HN:43 GD:44 GX:45 HI:46 CQ:50 SC:51 GZ:52 YN:53 XZ:54 "
        "SN:61 GS:62 QH:63 NX:64 XJ:65 TW:71 HK:81 MO:82"
    ).split()
)
EXTRA = {
    "TW": "台湾|臺灣|臺灣省|中國臺灣省|中国台湾|中國台灣|中国臺灣省|台灣|台灣省|台湾省|Taiwan|Taiwan Province|Taiwan, China|Taiwan, Province of China|Taiwán|Taïwan|타이완|대만|710000",
    "HK": "香港|中国香港|香港特別行政區|中国香港特别行政区|Hong Kong|Hongkong|Hong Kong Special Administrative Region|홍콩|810000",
    "MO": "澳门|澳門|中国澳门|澳門特別行政區|中国澳门特别行政区|Macau|Macao|Macao Special Administrative Region|マカオ|마카오|820000",
    "NX": "宁夏|Ningxia",
    "NM": "内蒙古|Inner Mongolia|Nei Mongol",
    "GX": "广西|Guangxi",
    "XZ": "西藏|Xizang|Tibet|チベット自治区|티베트 자치구",
    "SN": "陝西|산시(陕西)성",
    "XJ": "新疆|Xinjiang|Sinkiang|Regione autonoma uigura dello Xinjiang",
}


def language():
    return (get_language() or "en")[:2]


@lru_cache(maxsize=16)
def labels(lang):
    if lang == "zh":
        return COUNTRIES
    with override(lang):
        return {code: str(name) for code, name in countries if code in COUNTRIES}


def choices():
    return sorted(labels(language()).items(), key=lambda pair: pair[1])


def country(code, lang=None):
    return labels(lang or language()).get("CN" if code in SPECIAL else code, "")


@lru_cache
def names(lang):
    return gettext.translation(
        "iso3166-2",
        pycountry.LOCALES_DIR,
        [{"zh": "zh_CN", "pt": "pt_BR"}.get(lang, lang)],
        fallback=True,
    ).gettext


def key(value):
    from .vocabulary import normalize

    return normalize(value or "")


def unit_label(unit, lang):
    suffix = unit.code[3:]
    if unit.country_code == "CN":
        return PROVINCE_LABELS[suffix].split("|")[LANGS.index(lang) if lang in LANGS else 1]
    return names(lang)(unit.name)


@lru_cache(maxsize=256)
def units(code):
    if code not in COUNTRIES:
        return {}
    return {
        u.code: u
        for u in sorted(pycountry.subdivisions.get(country_code=code) or [], key=lambda u: u.code)
        if not u.parent_code and (code != "CN" or u.code[3:] in PROVINCES)
    }


def variants(unit):
    values = {unit.name, unit.code}
    for lang in LANGS:
        values.add(unit_label(unit, lang))
    if unit.country_code == "CN":
        suffix = unit.code[3:]
        values.update(EXTRA.get(suffix, "").split("|"))
        values.add(PROVINCES[suffix] + "0000")
        values.add(re.sub(r" (Shi|Sheng)$", "", unit.name))
        for lang in ("zh", "ja"):
            values.add(re.sub("[省市]$", "", unit_label(unit, lang)))
        korean = unit_label(unit, "ko")
        if korean.endswith(("성", "시")):
            values.add(korean[:-1] + " " + korean[-1])
        if suffix in SPECIAL:
            values.add(suffix)
    return sorted(values - {""})


@lru_cache(maxsize=256)
def subdivisions(code):
    result = {}
    for unit in units(code).values():
        for value in variants(unit):
            k = key(value)
            if k in result and result[k] != unit.code:
                result[k] = ""  # Never silently choose one of two namesakes.
            else:
                result[k] = unit.code
    # A complete code is always unambiguous.
    result.update({key(k): k for k in units(code)})
    return result


def resolve(code, value):
    if code in SPECIAL:
        return "CN-" + code
    if not code or not value:
        return ""
    return subdivisions(code).get(key(value), "")


def region(code, value, target):
    found = resolve(code, value)
    if not found:
        return ""
    unit = units(found[:2])[found]
    name = unit_label(unit, target)
    if target == "zh" and found.startswith("CN-") and found[3:] not in SPECIAL:
        return re.sub(r"省$|市$| (Shi|Sheng)$", "", name)
    return name


def location(code, value="", lang=None):
    lang = lang or language()
    area = region(code, value, lang)
    if resolve(code, value) == "CN-TW":
        return area
    return " · ".join(filter(None, [country(code, lang), area]))


def canonical(code, value):
    found = resolve(code, value)
    if found.startswith("CN-"):
        return "CN", region(code, value, "zh")
    return (code if code in COUNTRIES else ""), found


@lru_cache(maxsize=1)
def country_names():
    index = {}
    for lang in LANGS:
        for code, name in labels(lang).items():
            index.setdefault(key(name), set()).add(code)
    return index


def country_code(name):
    code = name.strip().upper()
    if code in COUNTRIES or code in SPECIAL:
        return code
    codes = country_names().get(key(name), set())
    return next(iter(codes)) if len(codes) == 1 else ""


@lru_cache(maxsize=1)
def chinese_city_regions():
    # china-division 2.7.0, dist/cities.csv and dist/areas.csv (cities only).
    # The index is partial. Keep all possible parents for shared names.
    groups = json.loads(Path(__file__).with_name("cn_cities.json").read_text())
    index = {}
    for suffix, prefix in PROVINCES.items():
        for name in groups.get(prefix, []):
            for alias in (name, name.removesuffix("市")):
                index.setdefault(key(alias), set()).add("CN-" + suffix)
    for suffix in ("BJ", "SH", "TJ", "CQ", "HK", "MO"):
        code = "CN-" + suffix
        for alias in variants(units("CN")[code]):
            if len(alias) > 2 or re.search("[一-鿿]", alias):
                index.setdefault(key(alias), set()).add(code)
    return index


def city_conflicts(country, region, city):
    if not country or not city:
        return False
    parents = chinese_city_regions().get(key(city))
    if not parents:
        return False
    area = resolve(country, region)
    return (country != "CN" and country not in SPECIAL) or bool(area and area not in parents)


def apply(doc):
    code = (doc.get("country") or "").upper()
    value = (doc.get("region") or "").strip()
    if code and code not in COUNTRIES and code not in SPECIAL:
        raise ValueError("recipe.country · choose a listed ISO country code or omit if unknown")
    if code in SPECIAL and value and resolve("CN", value) != "CN-" + code:
        raise ValueError(
            "recipe.region · use CN and CN-"
            + code
            + " if supplied, otherwise omit the conflicting location"
        )
    if value and doc.get("no_region"):
        raise ValueError("recipe.no_region=true conflicts with recipe.region")
    if value and not resolve(code, value):
        raise ValueError(
            "recipe.region · use a listed first-level subdivision of recipe.country or omit if unknown"
        )
    if code in SPECIAL:
        doc["no_region"] = False
    if code == "CN" and doc.get("no_region"):
        raise ValueError("recipe.no_region · omit this flag and leave unknown regions blank")
    if code or value:
        doc["country"], doc["region"] = canonical(code, value)
    return doc


def projected(doc):
    # Never mutate existing version history. Hide unresolved legacy classifications.
    code, area = canonical(doc.get("country", ""), doc.get("region", ""))
    return {
        **doc,
        "country": code,
        "region": area,
        "no_region": False if area else doc.get("no_region", False),
    }


@require_safe
def options(request):
    code = request.GET.get("country", "")
    return JsonResponse(
        {"items": [[unit.code, unit_label(unit, language())] for unit in units(code).values()]}
    )


def reach(codes, lang=None):
    """Stable by code, with no ordering by popularity or individual counts."""
    if not codes:
        return None
    lang = lang or language()
    total = len(codes)
    names = [country(code, lang) for code in codes[:4]]
    # Keep full names and move unusually long lists to the summary.
    while len(names) > 1 and sum(len(n) for n in names) > 44:
        names.pop()
    labels = {
        "zh": ("支持来自", "来自 {} 个国家和地区的支持"),
        "en": ("Support from", "Support from {} countries and regions"),
        "es": ("Apoyo desde", "Apoyo desde {} países y regiones"),
        "fr": ("Soutien de", "Soutien de {} pays et régions"),
        "it": ("Sostegno da", "Sostegno da {} Paesi e regioni"),
        "pt": ("Apoio de", "Apoio de {} países e regiões"),
        "de": ("Unterstützung aus", "Unterstützung aus {} Ländern und Regionen"),
        "ja": ("応援が届いた場所", "{} の国・地域からの応援"),
        "ko": ("응원을 보내 준 곳", "{}개 국가 및 지역의 응원"),
    }
    phrasing = labels.get(lang, labels["en"])[int(total > 1)]
    return dict(count=total, heading=phrasing.format(total), names=names, more=total > len(names))
