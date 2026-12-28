"""Delete one family recipe. Mail and storage I/O never hold a database write lock."""

import hashlib
import json

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core import signing
from django.db import transaction
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from . import archive, community, mail, media
from .models import (
    Book,
    Correspondence,
    CoverTranslation,
    Note,
    Page,
    Report,
    SearchTag,
    SupportOrigin,
    Tribute,
)
from .templatetags.words import registered_email
from .templatetags.words import say as t


def revision(book, user):
    # Include in-place edits (translations, photos, stories) as well as new versions.
    digest = hashlib.sha256()
    digest.update(str((book.pk, user.pk, user.email, book.public, book.hidden)).encode())
    for rows in (book.pages, book.memories, Tribute.objects.filter(page__book=book)):
        for row in rows.order_by("pk").values().iterator():
            digest.update(json.dumps(row, sort_keys=True, default=str).encode())
    return digest.hexdigest()


def erase(request, book):
    pages = book.pages.all()
    photos = set(pages.values_list("portrait_id", flat=True))
    photos.update(book.memories.values_list("portrait_id", flat=True))
    for case in Report.objects.filter(book=book, state__in=community.OPEN):
        community.audit(case, request, "obsolete")

    # Descendants keep their own documents and the credits copied when they forked.
    Book.objects.filter(parent__book=book).update(parent=None, proposal=None)
    Page.objects.filter(merged__book=book).update(merged=None)
    CoverTranslation.objects.filter(page__book=book).update(page=None)
    book.memories.all().delete()
    Tribute.objects.filter(page__book=book).delete()
    SearchTag.objects.filter(page__book=book).delete()
    book.stars.clear()
    book.agreements.clear()
    SupportOrigin.objects.filter(book=book).delete()

    # Keep empty foreign-key targets only where other people's writing or case
    # records depend on them. Never cascade a recipe deletion into their letters.
    threads = Correspondence.objects.filter(page__book=book)
    threads.filter(state="pending").update(state="closed", updated=timezone.now())
    keep = Note.objects.filter(page__book=book).values("page_id").union(threads.values("page_id"))
    pages.exclude(pk__in=keep).delete()
    if pages.exists() or Report.objects.filter(book=book).exists():
        pages.update(
            doc={},
            translations={},
            credits=[],
            approved=False,
            portrait=None,
            submission=None,
            submitted_values="",
            merged=None,
        )
        Book.objects.filter(pk=book.pk).update(
            deleted_at=timezone.now(), public=False, hidden=True, proposal=None, parent=None
        )
    else:
        book.delete()
    media.retire_photos(photos)


@login_required
@require_http_methods(["GET", "POST"])
def remove(request, pk):
    family = mail.household(request)
    book = get_object_or_404(Book, pk=pk, family=family)
    address = request.user.email if registered_email(request.user) else ""
    if request.method == "GET":
        with transaction.atomic():
            page = book.latest
            if not page:
                raise Http404
            token = signing.dumps(revision(book, request.user), salt="delete-recipe")
        return render(
            request, "delete_recipe.html", dict(b=book, p=page, address=address, token=token)
        )

    if request.POST.get("download") == "on":
        return archive.download(request, book_id=book.pk)
    if request.POST.get("confirm") != "on":
        raise Http404

    def changed():
        messages.error(
            request,
            t(
                "菜谱已变更，请重新查看后再删除。",
                "This recipe has changed. Review it before deleting.",
            ),
        )
        return redirect(book)

    try:
        expected = signing.loads(request.POST.get("token", ""), salt="delete-recipe", max_age=1800)
    except signing.BadSignature:
        return changed()
    backup = request.POST.get("email") == "on"
    if backup:
        from . import deletion_email

        if revision(book, request.user) != expected:
            return changed()
        if not address or not deletion_email.send(request, book):
            messages.error(
                request,
                t(
                    "压缩包未能发送，菜谱已保留。你可以直接下载。",
                    "Could not email the ZIP. Your recipe is still here. You can download it instead.",
                ),
            )
            return render(
                request,
                "delete_recipe.html",
                dict(
                    b=book,
                    p=book.latest,
                    address=address,
                    token=request.POST["token"],
                    retry_email=True,
                ),
            )
    with transaction.atomic():
        book = get_object_or_404(Book, pk=pk, family=family)
        if revision(book, request.user) != expected:
            return changed()
        erase(request, book)
    messages.success(
        request,
        t(
            "压缩包已发送至注册邮箱，菜谱已删除。",
            "ZIP sent to your registered email. Recipe deleted.",
        )
        if backup
        else t("菜谱已删除。", "Recipe deleted."),
    )
    return redirect(family)
