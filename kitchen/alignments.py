"""A recorder's classification of a recipe. Neither a cook rating nor a ranking."""

from datetime import date, timedelta
from zoneinfo import ZoneInfo

from django.db.models import Count
from django.utils import timezone

from . import vocabulary
from .models import Book
from .templatetags.words import say as t

PARENTS = {
    role: next(group for group in vocabulary.RELATIONS if role in group) for role in ("dad", "mom")
}


def options():
    return [
        dict(
            key="good",
            name=t("善良", "Good"),
            why=t("我希望全世界都能吃到这个。", "I want the whole world to taste this."),
            note=t("这是一份值得传承的家庭食谱。", "A family recipe worth passing down."),
            photo=t(
                "请上传一张家人与菜品的合照。", "Please share a photo of your family with the dish."
            ),
        ),
        dict(
            key="evil",
            name=t("邪恶", "Evil"),
            why=t(
                "我希望全世界都知道我吃过什么。",
                "I want the whole world to know what I had to eat.",
            ),
            note=t("这是一份值得存证的家庭食谱。", "A family recipe worth keeping on record."),
            photo=t(
                "如有历史影像资料，请一并提交。",
                "Please include any surviving photographic evidence.",
            ),
        ),
        dict(
            key="neutral",
            name=t("中立", "Neutral"),
            why=t(
                "虽然不知道他/她在干什么，但他/她看起来很有把握。",
                "I have no idea what they’re doing, but they look very confident.",
            ),
            note=t("这是一份值得研究的家庭食谱。", "A family recipe worth studying."),
            photo=t(
                "请尽可能记录现场情况，以便后续研究。",
                "Please document the scene for further research.",
            ),
        ),
    ]


def selected(key):
    return next(row for row in options() if row["key"] == key)


def distribution(books):
    counts = dict(books.order_by().values_list("alignment").annotate(n=Count("pk", distinct=True)))
    total = sum(counts.values())
    if not total:
        return []
    rows = options()
    # Largest remainders keep the three rounded percentages at exactly 100%.
    for row in rows:
        row["count"] = counts.get(row["key"], 0)
        row["percent"], row["remainder"] = divmod(row["count"] * 100, total)
    extra = 100 - sum(row["percent"] for row in rows)
    for row in sorted(rows, key=lambda row: -row["remainder"])[:extra]:
        row["percent"] += 1
    offset = 0
    for row in rows:
        row["offset"] = offset
        offset += row["count"]
        row["total"] = total
    return rows


def season():
    today = timezone.localdate(timezone=ZoneInfo("Asia/Shanghai"))
    for role, month, week in (("mom", 5, 2), ("dad", 6, 3)):
        first = date(today.year, month, 1)
        sunday = first + timedelta(days=(6 - first.weekday()) % 7 + 7 * (week - 1))
        if 0 <= (sunday - today).days < 7:
            return role
    return ""


def topic(role, key):
    names = {
        "dad": {
            "good": t("善良爸爸菜谱", "Good Dad Recipes"),
            "evil": t("邪恶爸爸菜谱", "Evil Dad Recipes"),
            "neutral": t("中立爸爸菜谱", "Neutral Dad Recipes"),
        },
        "mom": {
            "good": t("善良妈妈菜谱", "Good Mom Recipes"),
            "evil": t("邪恶妈妈菜谱", "Evil Mom Recipes"),
            "neutral": t("中立妈妈菜谱", "Neutral Mom Recipes"),
        },
    }
    return names[role][key]


def featured(role):
    if not role:
        return []
    return [dict(key=key, title=topic(role, key), role=role) for key in Book.Alignment.values]


def eligible(page):
    role = season()
    return bool(role and page.search_tags.filter(kind="relation", value__in=PARENTS[role]).exists())
