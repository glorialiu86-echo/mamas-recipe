"""Only public cards can request translation. Web requests never contact a model."""

import hashlib
import json
import re
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.db.models import Sum
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.http import require_safe

from . import catalog, community, places, short_provider, translations
from .models import CoverTranslation, CoverUsage, Page
from .templatetags.words import say

# One conservative reservation: <8192 input and <=640 output at ¥0.15/1.5 per million.
RESERVE = 2300
LANGS = {lang[:2] for lang, _ in settings.LANGUAGES}


def payload(page, target):
    d = page.doc
    return dict(
        source=d["language"],
        origin=translations.origin(d),
        target=target,
        title=d["title"],
        pride=d["pride"],
        ingredients=[
            i["name"]
            for i in d.get("ingredients", [])[:8]
            if i.get("name") and len(i["name"]) <= 48
        ],
    )


def identity(page, target):
    content = json.dumps(payload(page, target), sort_keys=True)
    return hashlib.sha256(("cover-v1" + content).encode()).hexdigest()


def needed(p):
    return (
        p.approved
        and p.book.public
        and not p.book.hidden
        and p.target in LANGS
        and p.target != translations.primary(p.doc.get("language", ""))
        and not p.localized
        and p.doc.get("title")
        and p.doc.get("pride")
    )


def prepare(cards, r):
    keys = {}
    for page in cards:
        translations.prepare(page, r)
        d = page.doc
        if not (page.approved and page.book.public and not page.book.hidden):
            continue
        page.public_card = True
        if translations.primary(d.get("language", "")) != page.target:
            # Only exact, unambiguous kinship labels. Preserve personal credits.
            roles = {
                "妈妈": ("妈妈", "Mom"),
                "爸爸": ("爸爸", "Dad"),
                "奶奶": ("奶奶", "Grandma"),
                "爷爷": ("爷爷", "Grandpa"),
            }
            credit = d.get("cook")
            if credit in roles:
                page.role = say(*roles[credit])
            elif page.target != "zh" and credit in {"Mom", "Dad", "Grandma", "Grandpa"}:
                page.role = say("", credit) or credit
            page.area = places.region(d.get("country"), d.get("region"), page.target)
        if needed(page):
            keys[page.pk] = identity(page, page.target)
    cached = CoverTranslation.objects.in_bulk(keys.values())
    for page in cards:
        if page.pk not in keys:
            continue
        row = cached.get(keys[page.pk])
        if row and row.ready:
            page.machine = row.ready
        elif settings.COVER_QUEUE and (
            not row or (row.due and row.due <= timezone.now() + timedelta(minutes=2))
        ):
            page.request_cover = keys[page.pk]


@require_safe
def updates(r):
    from .views import me

    target = translations.preferred(r)
    ids = r.GET.get("ids", "")
    if target not in LANGS or not re.fullmatch(r"[0-9]{1,15}(,[0-9]{1,15}){0,17}", ids):
        return JsonResponse({}, status=400)
    pages = catalog.current_pages(
        Page.objects.select_related("book").filter(pk__in=ids.split(","))
    ).exclude(book__family_id__in=community.ignored(me(r)))
    result = {}
    now = timezone.now()
    for p in pages:
        translations.prepare(p, r)
        if not needed(p):
            continue
        key = identity(p, target)
        row = CoverTranslation.objects.filter(pk=key).first()
        if not row and settings.COVER_QUEUE:
            row, _ = CoverTranslation.objects.get_or_create(
                pk=key, defaults=dict(page=p, target=target, due=now)
            )
        if row and row.ready:
            result[key] = row.ready
        elif row and row.due and row.due <= now + timedelta(minutes=2):
            result[key] = None
    return JsonResponse(result)


def validated(raw, source):
    result = json.loads(raw, object_pairs_hook=translations.unique_languages)
    if not isinstance(result, dict) or set(result) != {"pride", "title"}:
        raise ValueError
    for field, value in result.items():
        if (
            not isinstance(value, str)
            or not value.strip()
            or len(value) > 800
            or re.search(r"https?://|www\.|[\x00-\x08]", value, re.I)
            or translations.numbers(value) != translations.numbers(source[field])
        ):
            raise ValueError
    result["title"].encode()
    result["pride"].encode()
    if community.risk(result):
        raise ValueError
    return result


def public(row):
    p = catalog.current_pages(Page.objects.select_related("book").filter(pk=row.page_id)).first()
    if (
        p
        and row.target in LANGS
        and row.target not in p.translations
        and identity(p, row.target) == row.pk
    ):
        return p


@transaction.atomic
def claim():
    # SQLite transactions use BEGIN IMMEDIATE. Never hold the lock during inference.
    now = timezone.now()
    row = CoverTranslation.objects.filter(due__lte=now).order_by("due").first()
    if not row:
        return
    p = public(row)
    if not p:
        row.delete()
        return
    if (
        CoverUsage.objects.filter(started__gte=now - timedelta(minutes=1)).count()
        >= settings.COVER_RPM
    ):
        return
    spent = (
        CoverUsage.objects.filter(started__gte=now - timedelta(days=1)).aggregate(
            s=Sum("micro_yuan")
        )["s"]
        or 0
    )
    if spent + RESERVE > settings.COVER_DAILY_FEN * 10000:
        return
    row.due = now + timedelta(minutes=2)
    row.save(update_fields=["due"])
    use = CoverUsage.objects.create(
        model=short_provider.MODEL, target=row.target, micro_yuan=RESERVE
    )
    return row, use, payload(p, row.target)


def run_one():
    if not CoverTranslation.objects.filter(due__lte=timezone.now()).exists():
        return False
    item = claim()
    if not item:
        return False
    row, use, data = item
    try:
        raw, i, o = short_provider.translate(data)
        if type(i) is not int or type(o) is not int or min(i, o) < 0:
            raise ValueError
        use.input_tokens = i
        use.output_tokens = o
        use.micro_yuan = (15 * i + 150 * o + 99) // 100
        output = validated(raw, data)
        use.status = "ok"
    except Exception:
        # Never persist provider errors, request headers, prompts or response bodies.
        use.status = "failed"
    with transaction.atomic():
        use.save()
        current = CoverTranslation.objects.filter(pk=row.pk, due=row.due).first()
        if current:
            if not public(current):
                current.delete()
            else:
                if use.status == "ok":
                    current.ready = output
                    current.due = None
                else:
                    current.due = timezone.now() + timedelta(hours=6)
                current.save()
    return True
