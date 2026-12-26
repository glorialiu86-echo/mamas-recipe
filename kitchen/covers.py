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

from . import catalog, community, relationships, short_provider, translations
from .models import CoverTranslation, CoverUsage, Page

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
        **({"highlights": d["highlights"]} if d.get("highlights") else {}),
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


def role_key(page, target):
    raw = page.doc.get("relation", "")
    if (
        not raw
        or relationships.label(raw, target)
        or translations.primary(page.doc["language"]) == target
    ):
        return ""
    return hashlib.sha256(
        json.dumps(["role-v1", page.doc["language"], target, raw]).encode()
    ).hexdigest()


def keys(page):
    main = identity(page, page.target) if needed(page) else ""
    role = role_key(page, page.target)
    return main, role


def usable(page, ready):
    # Earlier caches could miss a changed unit after a fraction glyph. Fall
    # back to the source without replacing the cache or queuing another call.
    if not ready:
        return False
    for key in ("title", "pride", "relation"):
        if key in ready and translations.numbers(page.doc.get(key, "")) != translations.numbers(
            ready[key]
        ):
            return False
    return "highlights" not in ready or translations.matching_measures(
        page.doc.get("highlights", []), ready["highlights"]
    )


def prepare(cards, r):
    requests = {}
    for page in cards:
        translations.prepare(page, r)
        d = page.doc
        if not (page.approved and page.book.public and not page.book.hidden):
            continue
        page.public_card = True
        page.credit_role = d.get("relation") or d.get("cook")
        page.role = relationships.label(page.credit_role, page.target)
        if translations.primary(d.get("language", "")) != page.target:
            if page.target in LANGS:
                requests[page.pk] = keys(page)
    cached = CoverTranslation.objects.in_bulk({k for pair in requests.values() for k in pair if k})
    for page in cards:
        main, role = requests.get(page.pk, ("", ""))
        for key in (main, role):
            if not key:
                continue
            row = cached.get(key)
            if row and usable(page, row.ready):
                if key == main:
                    page.machine = row.ready
                else:
                    page.role = row.ready["relation"]
                    page.machine_role = True
            elif settings.COVER_QUEUE and (
                not row or (row.due and row.due <= timezone.now() + timedelta(minutes=2))
            ):
                page.request_cover = main + role


@require_safe
def updates(r):
    from .views import me

    target = translations.preferred(r)
    ids = r.GET.get("ids", "")
    if target not in LANGS or not re.fullmatch(r"[0-9]{1,15}(,[0-9]{1,15}){0,17}", ids):
        return JsonResponse({}, status=400)
    # Another tab can change the language cookie while this shelf is open.
    shelf_target = r.GET.get("target")
    if shelf_target is not None and shelf_target != target:
        return JsonResponse({})
    pages = catalog.current_pages(
        Page.objects.select_related("book").filter(pk__in=ids.split(","))
    ).exclude(book__family_id__in=community.ignored(me(r)))
    pairs = {}
    result = {}
    for p in pages:
        translations.prepare(p, r)
        pair = keys(p)
        pairs.setdefault(pair, p)
        if shelf_target and p.doc.get("title") in p.localized and p.doc.get("pride") in p.localized:
            # Two families can share the same machine key but approve different
            # wording during a poll. Never cache either family's words by hash.
            result[f"family:{p.pk}"] = {
                "title": p.localized[p.doc["title"]],
                "pride": p.localized[p.doc["pride"]],
                "role": pair[1],
            }
    cached = CoverTranslation.objects.in_bulk({key for pair in pairs for key in pair if key})
    queued = {}
    now = timezone.now()
    for (main, role), p in pairs.items():
        # An uncached caption already includes the role. Don't schedule a
        # separate role job while the caption is being translated.
        output = {}
        waiting = False
        for key in (main, role):
            if not key:
                continue
            row = cached.get(key)
            if row and usable(p, row.ready):
                output.update(row.ready)
            elif not row and settings.COVER_QUEUE and not waiting:
                queued.setdefault(key, CoverTranslation(pk=key, page=p, target=target, due=now))
                waiting = True
            elif row and row.due and row.due <= now + timedelta(minutes=2):
                waiting = True
        if waiting:
            # Keep null as the retry signal for older clients.
            result[main + role] = None
            if output and shelf_target:
                result["partial:" + main + role] = output
        elif output:
            result[main + role] = output
    if queued:
        # Another reader or the worker can win between lookup and insert.
        # Never overwrite its result or its reservation. The next poll reads it.
        CoverTranslation.objects.bulk_create(queued.values(), ignore_conflicts=True)
    return JsonResponse(result)


def validated(raw, source):
    result = json.loads(raw, object_pairs_hook=translations.unique_languages)
    expected = {"pride", "title", "relation", "highlights"}.intersection(source)
    if not isinstance(result, dict) or set(result) != expected:
        raise ValueError
    for field, value in result.items():
        original = source[field]
        limit = {"relation": 140, "highlights": 180}.get(field, 800)
        if field == "highlights":
            if not isinstance(value, list) or len(value) != len(original):
                raise ValueError
        else:
            value, original = [value], [original]
        for text, before in zip(value, original):
            if (
                not isinstance(text, str)
                or not text.strip()
                or len(text) > limit
                or re.search(r"https?://|www\.|[\x00-\x08]", text, re.I)
                or (field == "highlights" and len(text.splitlines()) != 1)
                or translations.numbers(text) != translations.numbers(before)
            ):
                raise ValueError
            text.encode()
    if community.risk(result):
        raise ValueError
    return result


def public(row):
    # The family may publish a new method while a caption is pending. Only
    # accept the current public version of this book with the same input key.
    book = Page.objects.filter(pk=row.page_id).values("book_id")
    p = catalog.current_pages(Page.objects.select_related("book").filter(book_id__in=book)).first()
    if (
        p
        and row.target in LANGS
        and (
            role_key(p, row.target) == row.pk
            or (identity(p, row.target) == row.pk and not translations.family_lines(p, row.target))
        )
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
    role = role_key(p, row.target)
    if row.pk == role:
        data = dict(source=p.doc["language"], target=row.target, relation=p.doc["relation"])
    else:
        data = payload(p, row.target)
        if role and not CoverTranslation.objects.filter(pk=role).exists():
            data["relation"] = p.doc["relation"]
    return row, use, data, role


def run_one():
    if not CoverTranslation.objects.filter(due__lte=timezone.now()).exists():
        return False
    item = claim()
    if not item:
        return False
    row, use, data, role = item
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
            page = public(current)
            if not page:
                current.delete()
            else:
                current.page = page
                if use.status == "ok":
                    if "relation" in output and role != current.pk:
                        text = output.pop("relation")
                        if role_key(current.page, current.target) == role:
                            CoverTranslation.objects.get_or_create(
                                pk=role,
                                defaults=dict(
                                    page=current.page,
                                    target=current.target,
                                    ready={"relation": text},
                                ),
                            )
                    current.ready = output
                    current.due = None
                else:
                    current.due = timezone.now() + timedelta(hours=6)
                current.save()
    return True
