"""Private by default. Never serialize album entries into a recipe document."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core import signing
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404 as get
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST
from jsonschema import ValidationError as InvalidDocument

from . import community, intake, media, protocol, safety, translations
from .forms import photo
from .models import TERMS_VERSION, Book, Confirmation, Memory, Portrait
from .templatetags.words import say as t


def labels():
    return {
        "first": t("第一次吃到它", "The first time I tasted it"),
        "why": t("为什么一直记得", "Why it stayed with me"),
        "story": t("我家的故事", "A family story"),
        "interview": t("今天聊完，想说的话", "After our conversation"),
    }


def extract(doc):
    entries = doc.pop("memories", [])
    if doc.get("story", "").strip():
        entries = [dict(kind="story", text=doc["story"]), *entries]
    doc["story"] = ""
    return entries


def attach(book, entries):
    for entry in entries:
        if not book.memories.filter(kind=entry["kind"], text=entry["text"].strip()).exists():
            book.memories.create(kind=entry["kind"], text=entry["text"].strip())


def visible(request):
    allowed = Q(public=True, book__hidden=False)
    if request.user.is_authenticated:
        allowed |= Q(book__family__manager=request.user)
    return Memory.objects.filter(allowed)


def show(r, pk):
    item = get(visible(r).select_related("book__family"), pk=pk)
    shared = item.public and not item.book.hidden
    # Memory consent is independent. Even the owner must not share a newer draft.
    recipe = None
    if shared and item.book.public:
        recipe = item.book.pages.filter(approved=True).order_by("-number").first()
    chosen = r.GET.get("read")
    readings = (
        translations.readings([item.text], item.translations) if item.public and item.text else {}
    )
    reading = readings.get(chosen)
    return render(
        r,
        "memory.html",
        dict(
            item=item,
            shared=shared,
            recipe=recipe,
            readings=readings,
            chosen=chosen if reading else None,
            reading=reading[0] if reading else None,
            target=translations.preferred(r),
            owner=r.user.pk == item.book.family.manager_id,
        ),
    )


def image(r, pk):
    item = get(visible(r), pk=pk, portrait__isnull=False)
    if "shared" in r.GET and (
        not item.public or item.book.hidden or str(item.revision) != r.GET.get("rev")
    ):
        raise Http404
    return media.serve(r, item.portrait, public=item.public and not item.book.hidden)


@login_required
def album(r, pk):
    book = get(Book, pk=pk, family__manager=r.user)
    context = {}
    if r.method == "POST" and "import" in r.POST:
        try:
            entries = extract(intake.unpack(intake.read_input(r)))
            if not entries:
                raise protocol.FieldError(
                    "recipe.memories missing. Include only explicitly requested, confirmed memories. If none, ask for permission first."
                )
        except (ValueError, KeyError, TypeError, InvalidDocument, RecursionError) as error:
            context = intake.instructions(r)
            messages.error(r, intake.feedback(r, context, error))
        else:
            if safety.denied(entries, channel="story_import"):
                messages.error(r, safety.message())
                return redirect("memories", pk=pk)
            with transaction.atomic():
                attach(book, entries)
            messages.success(
                r,
                t(
                    "记忆已私藏。配方和宣言没有改动。",
                    "Memories saved privately. The recipe and pride line are unchanged.",
                ),
            )
            return redirect("memories", pk=pk)
    elif r.method == "POST":
        files = r.FILES.getlist("photos")
        keys = r.POST.getlist("photo_key")
        text = r.POST.get("text", "").strip()
        kind = r.POST.get("kind", "story")
        try:
            if (
                not (text or files or keys)
                or len(text) > 4000
                or kind not in labels()
                or "\x00" in text
            ):
                raise ValidationError(
                    t(
                        "写几句或挑一张照片吧，文字最多 4000 字。",
                        "Add a photo or up to 4,000 characters.",
                    )
                )
            if safety.denied(text, channel="story"):
                raise ValidationError(safety.message())
            if (files or keys) and (
                not r.POST.get("permission")
                or sum(f.size for f in files) > 10000000
                or len(files) + len(keys) > 10
            ):
                raise ValidationError(
                    t(
                        "请确认照片授权，一次最多 10 张、合计 10 MB。",
                        "Confirm permission. Up to 10 photos and 10 MB per batch.",
                    )
                )
            photo_kind = "measure" if r.POST.get("measure") == "on" else "photo"
            pictures = [photo(f) for f in files]
            with transaction.atomic():
                if text:
                    book.memories.create(kind=kind, text=text)
                for key in keys:
                    portrait = media.claim(book.family, key)
                    Confirmation.record(book.family, "photo-storage", portrait)
                    book.memories.create(kind=photo_kind, portrait=portrait)
                for img in pictures:
                    portrait = media.fallback(book.family, img, None)
                    Confirmation.record(book.family, "photo-storage", portrait)
                    book.memories.create(kind=photo_kind, portrait=portrait)
            return redirect("memories", pk=pk)
        except ValidationError as exc:
            messages.error(r, exc.messages[0])
    return render(
        r,
        "memories.html",
        dict(
            b=book,
            latest=book.latest,
            items=book.memories.order_by("-id"),
            choices=labels(),
            **context,
        ),
    )


def preview_identity(request, item, page=None):
    # Album and recipe checkboxes are distinct decisions about one exact preview.
    return [
        request.user.pk,
        item.pk,
        item.revision,
        item.portrait_id,
        page.pk if page else None,
        TERMS_VERSION,
    ]


def preview_token(request, item, page=None):
    return signing.dumps(preview_identity(request, item, page), salt="memory-release")


def matches(request, token, item, page=None):
    try:
        check = signing.loads(token, salt="memory-release", max_age=1800)
        return check == preview_identity(request, item, page)
    except signing.BadSignature:
        return False


def release(request, item):
    Confirmation.record(
        item.book.family,
        "photo-public" if item.portrait_id else "story",
        item.portrait if item.portrait_id else item,
    )
    if not item.public and community.gate(request, item):
        return False
    item.public = True
    item.revision += 1
    item.save(update_fields=["revision", "public"])
    return True


def remove_private(request, item, *, confirm):
    # A release or an edit in a different tab invalidates this decision.
    conflict = t("记录已变，请回相册重新确认。", "This entry changed. Check the album again.")
    if item.public:
        return HttpResponse(conflict, status=409)
    versions = item.book.pages.filter(portrait_id=item.portrait_id) if item.portrait_id else None
    identity = preview_identity(request, item, item.book.latest if item.portrait_id else None)
    if not confirm:
        return render(
            request,
            "delete_memory.html",
            {
                "item": item,
                "cover": versions is not None and versions.exists(),
                "delete_token": signing.dumps(identity, salt="memory-delete"),
            },
        )
    try:
        checked = signing.loads(request.POST.get("token", ""), salt="memory-delete", max_age=1800)
    except signing.BadSignature:
        checked = None
    if checked != identity:
        return HttpResponse(conflict, status=409)

    photo = item.portrait
    community.close_submission(request, item)
    Confirmation.record(
        item.book.family, "photo-deleted" if photo else "story-deleted", photo or item
    )
    if versions is not None:
        versions.update(portrait=None)
    item.delete()
    # Keep object keys for the existing offline cleaner. Retired bytes must not
    # be served or included in new portable exports while awaiting cleanup.
    if photo:
        Portrait.objects.filter(pk=photo.pk, page=None, note=None, memory=None).update(
            state="retired"
        )
    return redirect("memories", pk=item.book_id)


@login_required
@require_POST
@transaction.atomic
def change(r, pk):
    item = get(Memory.objects.select_for_update(), pk=pk, book__family__manager=r.user)
    action = r.POST.get("action")
    if action in ("check-delete", "delete"):
        return remove_private(r, item, confirm=action == "delete")
    if action == "preview" and not item.book.hidden:
        token = preview_token(r, item)
        return render(r, "memory.html", dict(item=item, token=token))
    if action == "publish" and not item.book.hidden and r.POST.get("consent"):
        if not matches(r, r.POST.get("token", ""), item):
            return HttpResponse(t("请重新预览这一页。", "Preview this memory again."), status=409)
        if community.limited(f"contribute:{item.book.family_id}", 30, 600):
            return HttpResponse(status=429)
        release(r, item)
        return redirect("memories", pk=item.book_id)
    elif action == "hide":
        if item.portrait_id:
            Confirmation.record(item.book.family, "photo-withdrawn", item.portrait)
        community.close_submission(r, item)
        item.public = False
    elif action == "edit" and not item.portrait_id:
        text = r.POST.get("text", "").strip()
        if not text or len(text) > 4000 or "\x00" in text:
            return HttpResponse(status=400)
        if safety.denied(text, channel="story_edit"):
            messages.error(r, safety.message())
            return redirect("memories", pk=item.book_id)
        community.close_submission(r, item)
        if text != item.text:
            item.translations = {}
        item.text = text
        item.public = False
    else:
        return HttpResponse(status=400)
    item.revision += 1
    item.save()
    return redirect("memories", pk=item.book_id)
