"""Album items have their own visibility and never enter recipe exports."""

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
from .models import TERMS_VERSION, Book, Confirmation, Memory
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


def attach(request, book, entries):
    """Interview fragments are paragraphs of the same family story."""
    paragraphs = [entry["text"].strip() for entry in entries if entry["text"].strip()]
    if not paragraphs:
        return []
    story = book.memories.select_for_update().filter(portrait=None).first()
    text = "\n\n".join(paragraphs)
    if not story:
        kind = entries[0].get("kind", "story") if len(entries) == 1 else "story"
        return [book.memories.create(kind=kind, text=text)]
    # Older import clients can send more text without first loading the story.
    # Preserve the original and never publish a previous private story on import.
    if text == story.text or story.text.endswith("\n\n" + text):
        return []
    community.close_submission(request, story)
    story.text += "\n\n" + text
    story.translations = {}
    story.revision += 1
    story.public = False
    story.save(update_fields=["text", "translations", "revision", "public"])
    return []


def share_new(request, book, created, *, allowed=True, selected=False):
    """Respect this save's selection only for items it actually created."""
    if not created:
        return
    shared = 0
    if (
        allowed
        and book.public
        and (selected or request.POST.get("publish_memories") == "on")
        and not book.hidden
        and not community.limited(f"contribute:{book.family_id}", 30, 600)
    ):
        for item in created:
            if release(request, item):
                shared += 1
    if shared == len(created) or not allowed or request.POST.get("publish_memories") != "on":
        return
    elif shared:
        result = t("部分新记忆仍为私藏", "Some new memories are private")
    else:
        result = t("新记忆已私藏", "New memories are private")
    messages.info(request, result)


def family_items(book):
    # Cover and method photos belong to their recipe page, not the family gallery.
    return (
        book.memories.filter(step_page=None, ingredient_page=None, portrait__page=None)
        .exclude(kind="measure")
        .order_by("pk")
    )


def editor_changes(request, book):
    """Validate only the items changed by this edit. Lock them until the page is saved."""
    changes = request.POST.getlist("memory_change")
    legacy = request.POST.getlist("story_edit")
    if not changes and not legacy:
        return []
    invalid = t("这段记忆已更改，请重新核对。", "This memory has changed. Please check it again.")
    if not book:
        raise ValidationError(invalid)
    pending = {}
    for index, value in enumerate(changes + legacy):
        ident, _, rest = value.partition(":")
        revision, _, rest = rest.partition(":")
        if not ident.isascii() or not ident.isdigit() or len(ident) > 18 or int(ident) in pending:
            raise ValidationError(invalid)
        if index < len(changes):
            action, _, text = rest.partition(":")
            if action not in ("private", "public", "delete"):
                raise ValidationError(invalid)
        else:
            action, text = "edit", rest
        pending[int(ident)] = revision, action, text.strip()

    items = family_items(book).select_for_update().filter(pk__in=pending)
    result = []
    for item in items:
        revision, action, text = pending[item.pk]
        if str(item.revision) != revision:
            return None
        if action == "edit":
            if item.portrait_id:
                raise ValidationError(invalid)
            action = (
                "public"
                if item.public and request.POST.get("publish_memories") == "on"
                else "private"
            )
        if action != "delete" and not item.portrait_id and text != item.text:
            if (
                not 0 < len(text) <= max(84000, len(item.text))
                or "\x00" in text
                or safety.denied(text, channel="story_edit")
            ):
                raise ValidationError(safety.message())
        result.append((item, action, text))
    return result if len(result) == len(pending) else None


def apply_editor_changes(request, changes, *, published):
    for item, action, text in changes:
        if action == "delete":
            delete_item(request, item)
            continue
        if not item.portrait_id and text != item.text:
            community.close_submission(request, item)
            item.text, item.translations, item.public = text, {}, False
            item.revision += 1
            item.save()
        if action == "private" and item.public:
            community.close_submission(request, item)
            item.public = False
            item.revision += 1
            item.save(update_fields=["public", "revision"])
        elif published and action == "public" and not item.public:
            release(request, item)


def public_items():
    return (
        Q(public=True, book__public=True, book__hidden=False)
        & (Q(step_page=None) | Q(step_page__approved=True))
        & (Q(ingredient_page=None) | Q(ingredient_page__approved=True))
    )


def visible(request):
    allowed = public_items()
    if request.user.is_authenticated:
        allowed |= Q(book__family__manager=request.user)
    return Memory.objects.filter(allowed)


def show(r, pk):
    item = get(visible(r).select_related("book__family"), pk=pk)
    shared = item.public and item.can_share
    # A shared memory links only to a published revision.
    recipe = None
    if shared:
        pages = item.book.pages.filter(approved=True)
        if version := item.ingredient_page_id or item.step_page_id:
            pages = pages.filter(pk=version)
        recipe = pages.order_by("-number").first()
    target = translations.preferred(r)
    readings = translations.readings([item.text], item.translations) if shared and item.text else {}
    chosen = r.GET.get("read")
    if chosen != "original" and chosen not in readings:
        chosen = target
    reading = readings.get(chosen)
    if recipe:
        display = chosen if chosen in readings else target
        title = recipe.doc.get("title", "")
        recipe.display_title = translations.family_lines(recipe, display).get(title, title)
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
            target=target,
            owner=r.user.pk == item.book.family.manager_id,
        ),
    )


def image(r, pk):
    item = get(visible(r), pk=pk, portrait__isnull=False)
    if "shared" in r.GET and (
        not item.public or not item.can_share or str(item.revision) != r.GET.get("rev")
    ):
        raise Http404
    return media.serve(r, item.portrait, public=item.public and item.can_share)


@login_required
def album(r, pk):
    book = get(Book, pk=pk, family__manager=r.user)
    context = {}
    if r.method == "POST" and "import" in r.POST:
        try:
            entries = extract(intake.unpack(intake.read_input(r)))
            if not entries:
                raise protocol.FieldError(
                    "recipe.memories missing. Include the related family stories shared in the conversation. Never invent a memory."
                )
        except (ValueError, KeyError, TypeError, InvalidDocument, RecursionError) as error:
            context = intake.instructions(r)
            messages.error(r, intake.feedback(r, context, error))
        else:
            if safety.denied(entries, channel="story_import"):
                messages.error(r, safety.message())
                return redirect("memories", pk=pk)
            with transaction.atomic():
                book = get(Book, pk=pk, family__manager=r.user)
                share_new(r, book, attach(r, book, entries))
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
            if sum(f.size for f in files) > 10000000 or len(files) + len(keys) > 10:
                raise ValidationError(
                    t(
                        "一次最多 10 张，共 10 MB。",
                        "Up to 10 photos, 10 MB total.",
                    )
                )
            photo_kind = "measure" if r.POST.get("measure") == "on" else "photo"
            pictures = [photo(f) for f in files]
            with transaction.atomic():
                book = get(Book, pk=pk, family__manager=r.user)
                created = []
                if text:
                    created.extend(attach(r, book, [{"text": text}]))
                for key in keys:
                    portrait = media.claim(book.family, key)
                    created.append(book.memories.create(kind=photo_kind, portrait=portrait))
                for img in pictures:
                    portrait = media.fallback(book.family, img, None)
                    created.append(book.memories.create(kind=photo_kind, portrait=portrait))
                share_new(r, book, created)
            return redirect("memories", pk=pk)
        except ValidationError as exc:
            messages.error(r, exc.messages[0])
    items = book.memories.select_related("step_page", "ingredient_page").order_by("-id")
    for item in items:
        if item.can_share and (not item.public or not item.portrait_id):
            item.release_token = preview_token(r, item)
    return render(
        r,
        "memories.html",
        dict(
            b=book,
            latest=book.latest,
            items=items,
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
    if not item.can_share:
        return False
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

    delete_item(request, item, versions)
    return redirect("memories", pk=item.book_id)


def delete_item(request, item, versions=None):
    photo = item.portrait
    community.close_submission(request, item)
    Confirmation.record(
        item.book.family, "photo-deleted" if photo else "story-deleted", photo or item
    )
    if versions is not None:
        versions.update(portrait=None)
    item.delete()
    if photo:
        media.retire_unused(photo)


@login_required
@require_POST
@transaction.atomic
def change(r, pk):
    item = get(Memory.objects.select_for_update(), pk=pk, book__family__manager=r.user)
    action = r.POST.get("action")
    if action in ("check-delete", "delete"):
        return remove_private(r, item, confirm=action == "delete")
    if action == "preview" and item.can_share:
        token = preview_token(r, item)
        return render(r, "memory.html", dict(item=item, token=token))
    if action == "publish" and item.can_share:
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
        publish = item.can_share and r.POST.get("publish_memories") == "on"
        if (publish or "token" in r.POST) and not matches(r, r.POST.get("token", ""), item):
            return HttpResponse(
                t(
                    "这段记忆已更改，请重新核对。",
                    "This memory has changed. Please check it again.",
                ),
                status=409,
            )
        if publish and community.limited(f"contribute:{item.book.family_id}", 30, 600):
            return HttpResponse(status=429)
        if publish and text == item.text and item.public:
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
    if action == "edit" and publish:
        release(r, item)
    return redirect("memories", pk=item.book_id)
