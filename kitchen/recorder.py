import random

from django.utils.translation import get_language

from .templatetags.words import say as t


def nickname_suggestions():
    adjectives = t(
        "暖暖的 香香的 圆圆的 软软的 甜甜的 快乐的 爱笑的",
        "Cozy Happy Sunny Little Merry Jolly Tiny",
    )
    foods = t(
        "汤圆 饺子 米糕 豆包 板栗 蜜桃 红豆 南瓜 青梅",
        "Dumpling Peach Bean Pumpkin Chestnut Plum Biscuit Cherry Toast",
    )
    space = "" if get_language() in ("zh-hans", "ja", "de") else " "
    names = [a + space + f for a in adjectives.split() for f in foods.split()]
    return random.sample(names, 12)


def gender_choices():
    return [
        ("", t("不愿透露", "Prefer not to say")),
        ("female", t("女", "Female")),
        ("male", t("男", "Male")),
        ("other", t("其他", "Other")),
    ]


def decade_choices():
    return [
        ("", t("不愿透露", "Prefer not to say")),
        ("1950", t("50 后及以前", "1950s or earlier")),
        *(
            (str(year), t(f"{year % 100:02} 后", "{year}s").format(year=year))
            for year in range(1960, 2030, 10)
        ),
    ]
