"""Index the latest approved version only. No stories, quotes, photos or correspondence."""

from django.db import models, transaction
from django.db.models.signals import post_save
from django.dispatch import receiver

from . import places, translations
from .models import Book, Family, Page, SearchTag
from .vocabulary import credit_role, normalize


def tokens(value):
    # Positional FTS phrases of characters also work for one/two Han characters
    # and partial words. Keep an explicit boundary between words.
    return " ".join(ch if ch != " " else "gap" for ch in value)


def entries(page):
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
    if page.translations:
        source = translations.lines(d)
        for values in page.translations.values():
            if len(source) == len(values):
                lookup = dict(zip(source, values))
                fields["title"].append(lookup.get(d.get("title")))
                fields["ingredient"].extend(lookup.get(name) for name in names)
    for kind, items in fields.items():
        for value in sorted({normalize(s) for s in items if s} - {""}):
            yield dict(
                page_id=page.pk, kind=kind, value=value, tokens="gap " + tokens(value) + " gap"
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
        SearchTag.objects.bulk_create([SearchTag(**row) for row in entries(page)], batch_size=200)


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
