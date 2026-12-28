"""Private, per-household archive. Never reuse the public recipe response as a backup."""

import json
from tempfile import TemporaryFile
from threading import BoundedSemaphore
from zipfile import ZIP_DEFLATED, ZipFile

from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import FileResponse, Http404
from django.shortcuts import render
from django.template.loader import render_to_string
from django.utils import timezone
from django.views.decorators.http import require_POST

from . import community, intake, mail
from .archive_media import ArchiveMediaError, write_photo
from .models import Correspondence, Family, Memory, Note, Page
from .templatetags.words import memory_label, say

# Leave other threads available for ordinary page views and edits.
_builder = BoundedSemaphore(1)


def fields(obj, names):
    return {name: getattr(obj, name) for name in names.split()}


def note_data(note):
    return dict(
        **fields(note, "id kind practice changes result country region city share_origin"),
        family=note.family.name,
        created=note.created.isoformat(),
        thanked_at=note.thanked_at.isoformat() if note.thanked_at else None,
    )


@transaction.atomic
def snapshot(family_id, manager_id, *, book_id=None):
    """Only database reads here. Resolve all links before starting any storage I/O."""
    family = Family.objects.get(pk=family_id, manager_id=manager_id, manager__is_active=True)
    photos = {}

    def photo_ref(photo):
        if photo is None:
            return None
        # One shared reference for covers reused across revisions and the album.
        return photos.setdefault(photo.pk, (photo, {}))[1]

    selected = family.books.order_by("pk")
    if book_id is not None:
        selected = selected.filter(pk=book_id)
    books = {
        b.pk: dict(
            **fields(b, "id public hidden alignment parent_id proposal_id"), pages=[], memories=[]
        )
        for b in selected
    }
    if book_id is not None and not books:
        raise Family.DoesNotExist
    pages = {}
    ingredient_lists = {}
    for p in (
        Page.objects.filter(book__in=selected)
        .select_related("portrait", "tribute")
        .order_by("book_id", "-number")
    ):
        card = getattr(p, "tribute", None)
        row = dict(
            **fields(p, "id number doc approved warm translations credits merged_id"),
            created=p.created.isoformat(),
            photo=photo_ref(p.portrait),
            tribute=fields(card, "relation custom labels enabled photo_id revision")
            if card
            else None,
            responses=[],
        )
        pages[p.pk] = row
        ingredient_lists[p.book_id, p.pk] = p.doc.get("ingredients", [])
        books[p.book_id]["pages"].append(row)

    for m in Memory.objects.filter(book__in=selected).select_related("portrait").order_by("pk"):
        step = pages.get(m.step_page_id)
        items = ingredient_lists.get((m.book_id, m.ingredient_page_id), [])
        number = m.ingredient_number or 0
        linked = m.kind == "measure" and 1 <= number <= len(items)
        books[m.book_id]["memories"].append(
            dict(
                **fields(
                    m, "id kind text translations public revision step_number ingredient_number"
                ),
                photo=photo_ref(m.portrait),
                step_version=step["number"] if step else None,
                ingredient_version=pages[m.ingredient_page_id]["number"] if linked else None,
                ingredient_name=items[number - 1].get("name", "") if linked else None,
            )
        )

    # Public feedback has permission to accompany a version, never its author's media.
    received = (
        Note.objects.filter(
            page__book__in=selected,
            page__book__public=True,
            page__book__hidden=False,
            page__approved=True,
            hidden=False,
        )
        .exclude(family=family)
        .exclude(family_id__in=community.ignored(family))
    )
    for n in received.select_related("family").order_by("pk"):
        pages[n.page_id]["responses"].append(note_data(n))

    data = dict(
        format="mama-family/1",
        exported_at=timezone.now().isoformat(),
        family=fields(family, "id name home_country home_region"),
        books=list(books.values()),
    )
    if book_id is not None:
        data.update(sent=[], threads=[], confirmations=[], favorites=[], agreements=[])
        return data, photos

    sent = [
        dict(**note_data(n), page_id=n.page_id, hidden=n.hidden, photo=photo_ref(n.picture))
        for n in Note.objects.filter(family=family)
        .select_related("family", "picture")
        .order_by("pk")
    ]
    sources = (
        Page.objects.filter(
            pk__in=[n["page_id"] for n in sent if not n["hidden"]],
            approved=True,
            book__public=True,
            book__hidden=False,
        )
        .exclude(book__family_id__in=community.ignored(family))
        .select_related("book__family")
        .in_bulk()
    )
    for item in sent:
        source = sources.get(item["page_id"])
        if source and not item["hidden"]:
            item.update(
                title=source.doc.get("title"),
                recipient=source.book.family.name,
                version=source.number,
            )
    threads = []
    for thread in (
        Correspondence.objects.filter(mail.involved(family))
        .select_related("requester", "recipient")
        .prefetch_related("letters")
        .order_by("pk")
    ):
        incoming = thread.recipient_id == family.pk
        other = thread.requester if incoming else thread.recipient
        threads.append(
            dict(
                **fields(thread, "id reason state page_id"),
                incoming=incoming,
                other=other.name,
                created=thread.created.isoformat(),
                updated=thread.updated.isoformat(),
                letters=[
                    dict(
                        id=letter.pk,
                        sender=family.name if letter.sender_id == family.pk else other.name,
                        sent=letter.sender_id == family.pk,
                        body=letter.body,
                        created=letter.created.isoformat(),
                    )
                    for letter in sorted(thread.letters.all(), key=lambda x: x.pk)
                    if letter.sender_id in (family.pk, other.pk)
                ],
            )
        )
    confirmations = list(
        family.confirmation_set.order_by("pk").values(
            "purpose", "subject", "version", "recorded_at"
        )
    )
    for receipt in confirmations:
        receipt["recorded_at"] = receipt["recorded_at"].isoformat()
    data.update(
        sent=sent,
        threads=threads,
        confirmations=confirmations,
        favorites=list(family.stars.order_by("pk").values_list("pk", flat=True)),
        agreements=list(family.agreed_recipes.order_by("pk").values_list("pk", flat=True)),
    )
    return data, photos


def lines(value, indent=""):
    """Human-readable supplemental fields, including nested multilingual contributions."""
    if isinstance(value, dict):
        for key, item in value.items():
            if item or item == 0:
                if isinstance(item, (dict, list)):
                    yield f"{indent}{key}"
                    yield from lines(item, indent + "  ")
                else:
                    yield f"{indent}{key} · {item}"
    elif isinstance(value, list):
        for i, item in enumerate(value, 1):
            yield f"{indent}{i}."
            yield from lines(item, indent + "  ")
    else:
        yield indent + str(value)


def details(item, *keys):
    item["details"] = "\n".join(lines({key: item.get(key) for key in keys}))


def reading_copy(data):
    """Prepare the plain text and supplemental captions after serializing the stable manifest."""
    labels = intake.interview_fields()
    yield data["family"]["name"]
    yield data["exported_at"]
    yield say("含私藏资料，请妥善保管。", "Includes private material. Keep this copy safe.")

    def photo(item):
        image = item.get("photo")
        if image:
            if image.get("unavailable"):
                yield say("此照片已禁用", "Photo withheld")
            else:
                yield from (image[k] for k in ("base", "warm", "mask") if k in image)

    def note(n):
        details(n, "country", "region", "city", "practice")
        yield f"\n{n['family']} · {n['kind']} · {n['created']}"
        if n.get("title"):
            yield f"{n['recipient']} · {n['title']} · v{n['version']}"
        yield n["changes"]
        yield n["result"]
        yield n["details"]
        yield from photo(n)

    for book in data["books"]:
        for p in book["pages"]:
            doc = p["doc"]
            yield f"\n# {doc.get('title', '')} · v{p['number']} · {p['created']}"
            yield doc.get("cook", "")
            yield doc.get("pride", "")
            yield from photo(p)
            for key, label in labels.items():
                if key not in ("title", "cook") and doc.get(key):
                    value = intake.display_fact(key, doc[key]) or doc[key]
                    yield f"\n{label}\n{value}"
            if doc.get("story"):
                yield doc["story"]
            details(p, "credits", "translations", "tribute")
            yield p["details"]
            for n in p["responses"]:
                yield from note(n)
        for m in book["memories"]:
            yield f"\n## {memory_label(m['kind'])}"
            yield m["text"]
            yield from photo(m)
            details(m, "translations")
            if m["step_version"]:
                yield f"v{m['step_version']} · #{m['step_number']}"
            if m["ingredient_version"]:
                yield f"v{m['ingredient_version']} · #{m['ingredient_number']} · {m['ingredient_name']}"
            yield m["details"]
    if data["sent"]:
        yield "\n# " + say("我们写的信与复现", "Our letters and cooking notes")
        for n in data["sent"]:
            yield from note(n)
    for thread in data["threads"]:
        yield "\n# " + say("私信", "Private letters") + " · " + thread["other"]
        for letter in thread["letters"]:
            yield f"\n{letter['sender']} · {letter['created']}"
            yield letter["body"]


def write_archive(output, family_id, manager_id, *, book_id=None):
    data, photos = snapshot(family_id, manager_id, book_id=book_id)
    with ZipFile(output, "w") as archive:
        for photo, reference in photos.values():
            reference.update(write_photo(archive, family_id, photo))
        archive.writestr(
            "archive.json", json.dumps(data, ensure_ascii=False, indent=2), ZIP_DEFLATED
        )
        archive.writestr("family.txt", "\n".join(reading_copy(data)) + "\n", ZIP_DEFLATED)
        archive.writestr("index.html", render_to_string("family_archive.html", data), ZIP_DEFLATED)
    if not Family.objects.filter(
        pk=family_id, manager_id=manager_id, manager__is_active=True
    ).exists():
        raise Family.DoesNotExist


@login_required
@require_POST
def download(request, book_id=None):
    family = mail.household(request)
    if not _builder.acquire(blocking=False):
        response = render(request, "archive_error.html", status=503)
        response["Retry-After"] = "10"
        return response
    try:
        output = TemporaryFile()
        try:
            write_archive(output, family.pk, request.user.pk, book_id=book_id)
            output.seek(0)
            return FileResponse(
                output,
                as_attachment=True,
                filename="mamas-recipe.zip",
                content_type="application/zip",
            )
        except BaseException:
            output.close()
            raise
    except Family.DoesNotExist:
        raise Http404 from None
    except (ArchiveMediaError, OSError):
        return render(request, "archive_error.html", status=503)
    finally:
        _builder.release()
