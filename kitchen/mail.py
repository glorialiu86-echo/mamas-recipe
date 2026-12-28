from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_POST

from . import community, safety
from .models import Correspondence, LetterReport, Page, PrivateLetter
from .templatetags.words import say as t


def reasons():
    return {
        "memory": t("这道菜和我家的做法很像", "Our families make a similar dish"),
        "roots": t("想问问这道菜从哪里传来", "I’d love to learn where this dish came from"),
        "thanks": t("想私下向家人道谢", "I’d like to thank the family privately"),
    }


def household(request):
    family = getattr(request.user, "family", None)
    if not family:
        raise Http404
    return family


def involved(family):
    return Q(requester=family) | Q(recipient=family)


def between(family, other):
    return Correspondence.objects.filter(involved(family), involved(other))


def decorate(thread, family):
    thread.received = thread.recipient_id == family.pk
    thread.other = thread.requester if thread.received else thread.recipient
    thread.reason_text = reasons()[thread.reason]
    return thread


def threads(family):
    return (
        Correspondence.objects.filter(involved(family))
        .select_related("requester", "recipient", "page__book")
        .defer("page__translations", "page__credits")
    )


@login_required
@require_POST
@transaction.atomic
def invite(request, pk, v):
    family = household(request)
    page = get_object_or_404(
        Page.objects.select_related("book__family"),
        book_id=pk,
        number=v,
        approved=True,
        book__public=True,
        book__hidden=False,
        book__family__manager__is_active=True,
    )
    other = page.book.family
    if community.blocked(family, other):
        raise Http404
    reason = request.POST.get("reason", "")
    if (
        other == family
        or reason not in reasons()
        or set(request.POST) - {"csrfmiddlewaretoken", "reason"}
        or request.FILES
    ):
        return HttpResponse(status=400)
    existing = between(family, other).first()
    if existing:
        return redirect(existing)
    if family.outgoing.filter(created__gte=timezone.now() - timedelta(days=1)).count() >= 5:
        return HttpResponse(
            t("今天已申请五次，明天再来吧。", "Five requests in 24 hours. Please try tomorrow."),
            status=429,
        )
    # Unique unordered index also protects two simultaneous opposite requests.
    Correspondence.objects.bulk_create(
        [Correspondence(requester=family, recipient=other, page=page, reason=reason)],
        ignore_conflicts=True,
    )
    return redirect(between(family, other).get())


@login_required
def inbox(request):
    from .models import Note

    family = household(request)
    received = Note.objects.filter(
        page__book__family=family,
        page__book__public=True,
        page__book__hidden=False,
        page__approved=True,
        hidden=False,
    ).exclude(family=family).exclude(family_id__in=community.ignored(family))
    if request.GET.get("public") == "1":
        notes = received.select_related("family", "page").only(
            "family__name", "page__book_id", "page__number", "page__doc", "created", "result"
        )
        public = Paginator(notes.order_by("-pk"), 20).get_page(request.GET.get("page"))
        return render(request, "inbox.html", {"public": public, "total": public.paginator.count})
    box = Paginator(threads(family).order_by("-updated", "-pk"), 20).get_page(
        request.GET.get("page")
    )
    unread = set(
        PrivateLetter.objects.filter(thread__in=box.object_list, opened=False)
        .exclude(sender=family)
        .values_list("thread_id", flat=True)
    )
    for thread in box:
        decorate(thread, family)
        thread.unread = thread.pk in unread
    return render(request, "inbox.html", {"box": box, "total": received.count()})


@login_required
@require_http_methods(["GET", "POST"])
def correspondence(request, pk):
    family = household(request)
    thread = decorate(get_object_or_404(threads(family), pk=pk), family)
    if request.method == "POST":
        action = request.POST.get("action")
        scoped = Correspondence.objects.filter(pk=pk).filter(involved(family))
        now = timezone.now()
        if action == "accept" and thread.received:
            changed = scoped.filter(
                state="pending",
                page__approved=True,
                page__book__public=True,
                page__book__hidden=False,
                requester__manager__is_active=True,
            ).update(state="open", updated=now)
        elif action in ("decline", "cancel") and thread.received == (action == "decline"):
            changed = scoped.filter(state="pending").update(state="closed", updated=now)
        elif action == "close":
            changed = scoped.filter(state="open").update(state="closed", updated=now)
        elif action == "write":
            if community.limited(f"letters:{family.pk}", 20, 3600):
                return HttpResponse(status=429)
            body = request.POST.get("body", "").strip()
            if not body or len(body) > 4000 or request.FILES:
                return HttpResponse(
                    t("请写下 1 到 4000 字的信。", "Write a letter of 1 to 4,000 characters."),
                    status=400,
                )
            if safety.denied(body, channel="mail", include_review=True):
                messages.error(request, safety.message())
                return redirect(thread)
            # Serialize writes and closure on the same row. No stale form can bypass consent.
            with transaction.atomic():
                changed = scoped.filter(
                    state="open",
                    requester__manager__is_active=True,
                    recipient__manager__is_active=True,
                ).update(updated=now)
                if changed:
                    PrivateLetter.objects.create(thread=thread, sender=family, body=body)
        elif action == "report":
            letter_id = request.POST.get("letter", "")
            if not letter_id.isdecimal() or len(letter_id) > 18:
                raise Http404
            letter = get_object_or_404(
                thread.letters.exclude(sender=family),
                pk=letter_id,
            )
            with transaction.atomic():
                LetterReport.objects.get_or_create(letter=letter)
                scoped.update(state="closed", updated=now)
            messages.info(
                request,
                t(
                    "已停止通信，维护者只会收到被举报的这一封。",
                    "Correspondence closed. Only the reported letter goes to moderators.",
                ),
            )
            return redirect(thread)
        else:
            raise Http404
        if not changed:
            return HttpResponse(
                t(
                    "通信状态已更新，请返回信箱查看。",
                    "The status changed. Please return to the inbox.",
                ),
                status=409,
            )
        return redirect(thread)
    letters = Paginator(thread.letters.select_related("sender").order_by("-pk"), 15).get_page(
        request.GET.get("page")
    )
    ids = [letter.pk for letter in letters if letter.sender_id != family.pk and not letter.opened]
    if ids:
        thread.letters.filter(pk__in=ids).update(opened=True)
    return render(request, "correspondence.html", {"thread": thread, "letters": letters})
