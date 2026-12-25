"""Index the latest approved version only. No stories, quotes, photos or correspondence."""

from django.db import models, transaction
from django.db.models.signals import post_save
from django.dispatch import receiver

from . import places, translations
from .models import Book, CoverTranslation, Family, Page, SearchTag
from .vocabulary import credit_role, normalize


def tokens(value):
    # Positional FTS phrases of characters also work for one/two Han characters
    # and partial words. Keep an explicit boundary between words.
    return " ".join(ch if ch != " " else "gap" for ch in value)


def caption_keys(page, target):
    from . import covers

    doc = page.doc
    if not doc.get("language") or translations.primary(doc["language"]) == target:
        return
    if doc.get("title") and doc.get("pride") and not translations.family_lines(page, target):
        yield covers.identity(page, target), ("title", "title")
    role = covers.role_key(page, target)
    if role:
        # A translated nickname is searchable, never evidence of kinship.
        yield role, ("role_alias", "relation")


def tag(page, kind, value):
    return dict(page_id=page.pk, kind=kind, value=value, tokens="gap " + tokens(value) + " gap")


def entries(page, *, include_covers=False):
    d = page.doc
    code = d.get("country", "")
    found = places.resolve(code, d.get("region", ""))
    unit = places.units(found[:2]).get(found)
    names = [item["name"] for item in d.get("ingredients", [])]
    fields = {
        "title": [d.get("title")],
        "ingredient": names.copy(),
        "country": [places.canonical(code, "")[0]],
        "region": places.variants(unit) if unit else [],
        "family": [page.book.family.name],
        "cook": [d.get("cook")],
        "relation": [d.get("relation") or credit_role(d.get("cook"))],
        "festival": d.get("festivals", []),
    }
    for target in page.translations:
        lookup = translations.family_lines(page, target)
        if lookup:
            fields["title"].append(lookup.get(d.get("title")))
            fields["ingredient"].extend(lookup.get(name) for name in names)
    # Migration 0015 runs before the translation table exists.
    if include_covers:
        from .covers import LANGS, usable

        keys = dict(pair for target in LANGS for pair in caption_keys(page, target))
        for key, row in CoverTranslation.objects.in_bulk(keys).items():
            if not usable(page, row.ready):
                continue
            kind, field = keys[key]
            fields.setdefault(kind, []).append(row.ready.get(field))
    for kind, items in fields.items():
        for value in sorted({normalize(s) for s in items if s} - {""}):
            yield tag(page, kind, value)


@receiver(post_save, sender=CoverTranslation)
def caption_ready(sender, instance, raw, **kwargs):
    from .covers import LANGS, usable

    if raw or not instance.ready or not instance.page_id or instance.target not in LANGS:
        return
    if not usable(instance.page, instance.ready):
        return
    pair = dict(caption_keys(instance.page, instance.target)).get(instance.pk)
    if not pair:
        return
    kind, field = pair
    value = normalize(instance.ready.get(field) or "")
    if not value:
        return
    # Identical public versions can share one cached response.
    source = instance.page.doc[field]
    candidates = Page.objects.only("doc", "translations")
    if term := normalize(source):
        candidates = candidates.filter(search_tags__kind=field, search_tags__value=term)
    else:
        candidates = candidates.filter(**{"doc__" + field: source})
    indexed = SearchTag.objects.filter(kind=kind, value=value).values("page_id")
    pages = current_pages(candidates).exclude(pk__in=indexed)
    SearchTag.objects.bulk_create(
        [
            SearchTag(**tag(page, kind, value))
            for page in pages.iterator()
            if (instance.pk, pair) in caption_keys(page, instance.target)
        ],
        batch_size=200,
    )


def current_pages(pages):
    latest = Page.objects.filter(book_id=models.OuterRef("book_id"), approved=True).order_by(
        "-number"
    )
    return pages.filter(
        approved=True,
        book__public=True,
        book__hidden=False,
        pk=models.Subquery(latest.values("pk")[:1]),
    )


@transaction.atomic
def refresh(book_id):
    SearchTag.objects.filter(page__book_id=book_id).delete()
    page = (
        Page.objects.select_related("book__family")
        .filter(book_id=book_id, approved=True, book__public=True, book__hidden=False)
        .order_by("-number")
        .first()
    )
    if page:
        SearchTag.objects.bulk_create(
            [SearchTag(**row) for row in entries(page, include_covers=True)], batch_size=200
        )


@receiver(post_save, sender=Page)
def page_changed(sender, instance, created, update_fields, raw, **kwargs):
    if raw or (created and not instance.approved):
        return
    if update_fields is None or {"approved", "doc", "translations"} & update_fields:
        refresh(instance.book_id)


@receiver(post_save, sender=Book)
def visibility_changed(sender, instance, created, update_fields, raw, **kwargs):
    if not raw and not created and (update_fields is None or {"hidden", "public"} & update_fields):
        refresh(instance.pk)


@receiver(post_save, sender=Family)
def renamed(sender, instance, created, update_fields, raw, **kwargs):
    if not raw and not created and (update_fields is None or "name" in update_fields):
        for book_id in instance.books.filter(public=True).values_list("pk", flat=True):
            refresh(book_id)
