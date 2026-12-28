"""Small publication gate. Only the requested public item is reviewable."""

import hashlib
import json
import re
import unicodedata

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.cache import cache
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Case, Q, When
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404 as get
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from . import media, safety
from .models import Family, Memory, Note, Page, Portrait, Report, Steward, Tribute
from .templatetags.words import say as t

MODELS = {"page": Page, "memory": Memory, "note": Note, "tribute": Tribute}
OPEN = ("held", "reported", "escalated", "appealed")
TRAFFIC = re.compile(
    r"https?://|www\.|(?:t\.me|wa\.me|bit\.ly)/|[\w.+-]{1,64}@[\w.-]{1,128}\.[a-z]{2,}|(?:\+?\d[ -]?){11,15}\b|加微[信号]?|私聊返现|刷单返利|buy followers|guaranteed returns|send crypto|<script\b",
    re.I,
)
ADDRESS = re.compile(r"银行卡号|身份证号|home address|credit card number", re.I)


def risk(value):
    if safety.evaluate(value)[0]:
        return "safety"
    return legacy_risk(value)


def legacy_risk(value):
    normalized = unicodedata.normalize("NFKC", json.dumps(value, ensure_ascii=False))
    normalized = "".join(c for c in normalized if unicodedata.category(c) != "Cf")
    if TRAFFIC.search(normalized):
        return "contact"
    if re.search(
        r"发布你的住址|人肉搜索|去死吧|i will kill you|leak your address", normalized, re.I
    ):
        return "abuse"
    if ADDRESS.search(normalized):
        return "privacy"
    return ""


def limited(key, n, seconds):
    cache.add(key, 0, seconds)
    try:
        return cache.incr(key) > n
    except ValueError:
        return True


def blocked(a, b):
    return bool(
        a and b and Family.objects.filter(Q(pk=a.pk, blocked=b) | Q(pk=b.pk, blocked=a)).exists()
    )


def ignored(family):
    return family.blocked.values_list("pk", flat=True) if family else []


def scope(obj):
    if isinstance(obj, Tribute):
        page = obj.page
        item = obj.shared_photo
        return (
            page.book,
            page.book.family,
            page.doc["language"],
            [obj.relation, obj.custom, obj.labels, page.doc["pride"], page.doc["title"]],
            item.portrait if item else None,
        )
    if isinstance(obj, Page):
        return (
            obj.book,
            obj.book.family,
            obj.doc.get("language", ""),
            [obj.doc, obj.translations, [(c.get("family"), c.get("cook")) for c in obj.credits]],
            None,
        )
    if isinstance(obj, Note):
        return (
            obj.page.book,
            obj.family,
            obj.page.doc.get("language", ""),
            [
                obj.kind,
                obj.result,
                obj.changes,
                obj.country,
                obj.region,
                obj.city,
                *([obj.practice] if obj.practice else []),
            ],
            obj.picture,
        )
    # Never infer or disclose the language of a private recipe.
    fields = [obj.text]
    if obj.translations:
        fields.append(obj.translations)
    return obj.book, obj.book.family, "", fields, obj.portrait


def fingerprint(obj):
    _, family, _, fields, pic = scope(obj)
    return hashlib.sha256(
        json.dumps([family.name, fields, pic.pk if pic else None], sort_keys=True).encode()
    ).hexdigest()


def public(obj):
    if isinstance(obj, Tribute):
        return obj.enabled and public(obj.page)
    if isinstance(obj, Memory):
        return obj.public and obj.can_share
    page = obj if isinstance(obj, Page) else obj.page
    return (
        page.approved
        and page.book.public
        and not page.book.hidden
        and not getattr(obj, "hidden", False)
    )


def file_case(obj, state, reason):
    book, owner, lang, _, _ = scope(obj)
    return Report.objects.create(
        book=book,
        owner=owner,
        language=lang.split("-")[0].lower()[:12],
        kind=obj._meta.model_name,
        target=obj.pk,
        state=state,
        reason=reason,
        fingerprint=fingerprint(obj),
    )


def cases(obj):
    return Report.objects.filter(
        kind=obj._meta.model_name, target=obj.pk, fingerprint=fingerprint(obj)
    )


def gate(request, obj):
    _, owner, _, data, pic = scope(obj)
    latest = cases(obj).order_by("-pk").first()
    if latest is None and isinstance(obj, Page) and obj.number > 1:
        # A resubmission creates a new revision. Honor a decision only for
        # identical recipe content on the immediately preceding revision.
        prior = obj.book.pages.filter(number=obj.number - 1).first()
        if prior and fingerprint(prior) == fingerprint(obj):
            previous = cases(prior).order_by("-pk").first()
            if previous and previous.state == "cleared":
                latest = previous
    payload = [owner.name, data]
    level, _ = safety.evaluate(payload)
    if level == safety.Decision.BLOCK or (pic and media.prohibited(pic.checksum)):
        messages.error(request, safety.message())
        return True
    flagged = pic and (
        pic.flagged
        or (pic.checksum and Portrait.objects.filter(checksum=pic.checksum, flagged=True).exists())
    )
    if latest and latest.state == "cleared" and (not flagged or latest.reason == "image"):
        audit(latest, request, "shared")
        return False
    issue = "safety" if level == safety.Decision.REVIEW else legacy_risk(payload)
    if (
        not issue
        and Report.objects.filter(
            owner=owner,
            kind=obj._meta.model_name,
            fingerprint=fingerprint(obj),
            state__in=["removed", "denied"],
        ).exists()
    ):
        issue = "repeat"
    if limited(f"publish:{owner.pk}", 12, 600) and not issue:
        issue = "burst"
    if flagged:
        issue = "image"
    if latest and latest.state in ("held", "removed", "appealed", "denied"):
        issue = latest.reason
    elif issue:
        file_case(obj, "held", issue)
    if issue:
        messages.info(
            request,
            t(
                "这条还没公开。到「社区与申诉」查看原因或补充说明。",
                "Sharing paused. See Community & appeals for details.",
            ),
        )
    return bool(issue)


def close_submission(request, obj):
    for c in cases(obj).filter(state__in=OPEN):
        if c.state in ("held", "appealed"):
            audit(c, request, "removed" if c.decision else "cancelled")
        else:
            audit(c, request, "obsolete")


def target(case):
    cls = MODELS.get(case.kind)
    obj = cls.objects.filter(pk=case.target).first() if cls else None
    if isinstance(obj, Tribute) and not public(obj.page):
        return None
    if obj and scope(obj)[1].pk == case.owner_id and fingerprint(obj) == case.fingerprint:
        return obj


def audit(case, request, state):
    case.history.append(
        dict(user=request.user.pk, at=timezone.now().isoformat(), before=case.state, after=state)
    )
    case.state = state
    case.resolved = state not in OPEN
    case.save()


@require_POST
@transaction.atomic
def report(request, kind, pk):
    if kind not in MODELS:
        raise Http404
    obj = get(MODELS[kind], pk=pk)
    if not public(obj):
        raise Http404
    reason = request.POST.get("reason", "").strip()
    if not reason or len(reason) > 2000 or "\x00" in reason:
        return HttpResponse(status=400)
    if request.POST.get("hostility") == "1" and kind in ("page", "note"):
        reason = "[Abuse / 歧视或攻击] " + reason
    if limited("reports:" + request.writer_key, 8, 3600):
        return HttpResponse(status=429)
    c = cases(obj).filter(state__in=OPEN).first()
    if not c:
        c = file_case(obj, "reported", reason)
    elif reason not in c.reason.split("\n—\n") and len(c.reason) + len(reason) < 8000:
        c.reason += "\n—\n" + reason
        c.save(update_fields=["reason"])
    request.session["receipts"] = list(dict.fromkeys([c.pk, *request.session.get("receipts", [])]))[
        :20
    ]
    messages.info(request, t("已收到，交给维护者核查。", "Received for private review."))
    return redirect(obj.page if kind == "note" else obj)


def receipts(request):
    # The session holds only the last 20 IDs, never the reporter's words.
    rows = (
        Report.objects.filter(pk__in=request.session.get("receipts", []))
        .order_by("-pk")
        .values("id", "created", "state")
    )
    return render(request, "receipts.html", dict(rows=rows))


@login_required
@require_POST
@transaction.atomic
def block(request, pk):
    from .mail import between, household

    family = household(request)
    other = get(Family.objects.exclude(pk=family.pk), pk=pk)
    if request.POST.get("undo"):
        family.blocked.remove(other)
    else:
        family.blocked.add(other)
        between(family, other).update(state="closed", updated=timezone.now())
    return redirect("/community/")


def accessible(request):
    q = (
        Report.objects.filter(state__in=OPEN)
        .exclude(kind="legacy")
        .exclude(owner__manager=request.user)
    )
    if request.user.is_superuser:
        return q
    langs = (
        Steward.objects.filter(user=request.user, expires__gt=timezone.now())
        .exclude(language="")
        .values("language")
    )
    return q.filter(state="reported", language__in=langs, kind__in=["page", "note"])


@login_required
def desk(request):
    family = getattr(request.user, "family", None)
    own = (
        Report.objects.filter(owner=family)
        .exclude(state__in=["reported", "escalated", "dismissed"])
        .order_by("-updated")
        if family
        else []
    )
    moderation = (
        request.user.is_superuser
        or Steward.objects.filter(user=request.user, expires__gt=timezone.now()).exists()
    )
    queue = (
        Paginator(
            accessible(request).order_by(
                Case(When(state="escalated", then=0), When(state="appealed", then=1), default=2),
                "updated",
                "id",
            ),
            15,
        ).get_page(request.GET.get("page"))
        if moderation
        else None
    )
    rows = []
    if queue:
        for c in queue:
            obj = target(c)
            if obj and (c.state not in ("reported", "escalated") or public(obj)):
                if request.user.is_superuser:
                    _, _, _, data, pic = scope(obj)
                    rows.append(
                        dict(
                            id=c.pk,
                            kind=c.kind,
                            language=c.language,
                            state=c.state,
                            reason=c.reason,
                            appeal=c.appeal,
                            data=data,
                            photo=bool(pic),
                        )
                    )
                elif public(obj):
                    link = (
                        obj.get_absolute_url()
                        if c.kind == "page"
                        else obj.page.get_absolute_url() + f"#letter-{obj.pk}"
                    )
                    rows.append(dict(id=c.pk, kind=c.kind, language=c.language, link=link))
            elif request.user.is_superuser:
                rows.append(dict(id=c.pk, stale=True))
    own = Paginator(own, 15).get_page(request.GET.get("mine"))
    for c in own:
        obj = target(c)
        if isinstance(obj, Page):
            c.url = obj.get_absolute_url()
            c.label = obj.doc.get("title", "")
        elif isinstance(obj, Note):
            c.label = obj.result
        elif isinstance(obj, Memory):
            c.label = obj.text
        c.current = bool(obj)
    return render(
        request,
        "community.html",
        dict(
            own=own,
            queue=queue,
            rows=rows,
            moderation=moderation,
        ),
    )


@login_required
def evidence(request, pk):
    if not request.user.is_superuser:
        raise Http404
    case = get(accessible(request), pk=pk)
    obj = target(case)
    if not obj or (case.state in ("reported", "escalated") and not public(obj)):
        raise Http404
    return media.serve(request, scope(obj)[4], evidence=True)


def take_down(obj):
    if isinstance(obj, Tribute):
        obj.enabled = False
        obj.save(update_fields=["enabled"])
        return
    if isinstance(obj, Page):
        Tribute.objects.filter(page=obj).update(enabled=False)
        obj.approved = False
        obj.save(update_fields=["approved"])
        if obj.book.proposal_id == obj.pk:
            obj.book.proposal = None
            obj.book.save(update_fields=["proposal"])
        if not obj.book.pages.filter(approved=True).exists():
            obj.book.public = False
            obj.book.save(update_fields=["public"])
            obj.book.hide_memories()
        else:
            obj.book.hide_memories(page=obj)
        obj.correspondence_set.filter(state="pending").update(state="closed")
    elif isinstance(obj, Memory):
        obj.public = False
        obj.save(update_fields=["public"])
    else:
        obj.hidden = True
        obj.save(update_fields=["hidden"])


@login_required
@require_POST
@transaction.atomic
def decide(request, pk):
    act = request.POST.get("action")
    text = request.POST.get("text", "").strip()
    if len(text) > 300 or "\x00" in text:
        return HttpResponse(status=400)
    if act in ("appeal", "cancel", "share"):
        c = get(Report, pk=pk, owner__manager=request.user)
        obj = target(c)
        if act == "appeal" and safety.denied(text, channel="appeal"):
            return HttpResponse(safety.message(), status=400)
        if act == "appeal" and c.state in ("held", "removed") and text and obj:
            c.appeal = text
            audit(c, request, "appealed")
        elif act == "cancel" and c.state in ("held", "appealed"):
            audit(c, request, "cancelled" if not c.decision else "removed")
        elif (
            act == "share"
            and c.state == "cleared"
            and obj
            and isinstance(obj, Note)
            and public(obj.page)
            and not blocked(c.owner, obj.page.book.family)
        ):
            if cases(obj).order_by("-pk").first() != c or gate(request, obj):
                return HttpResponse(status=409)
            obj.hidden = False
            obj.save(update_fields=["hidden"])
        else:
            return HttpResponse(status=409)
        return redirect("/community/")
    c = get(accessible(request), pk=pk)
    obj = target(c)
    live = obj and (c.state not in ("reported", "escalated") or public(obj))
    if not request.user.is_superuser:
        if act != "escalate" or not live:
            raise Http404
        audit(c, request, "escalated")
    elif not live:
        audit(c, request, "obsolete")
    elif act in ("remove", "clear") and text:
        if safety.denied(text, channel="decision"):
            return HttpResponse(safety.message(), status=400)
        c.decision = text
        if act == "remove":
            pic = scope(obj)[4]
            if pic and pic.checksum and request.POST.get("prohibit") == "yes":
                c.prohibited_digest = pic.checksum
            if pic and request.POST.get("image"):
                Portrait.objects.filter(pk=pic.pk).update(flagged=True)
            take_down(obj)
            audit(c, request, "denied" if c.state == "appealed" else "removed")
        else:
            pic = scope(obj)[4]
            c.prohibited_digest = ""
            if pic and not public(obj):
                Portrait.objects.filter(pk=pic.pk).update(flagged=False)
            audit(c, request, "dismissed" if public(obj) else "cleared")
    else:
        return HttpResponse(status=400)
    return redirect("/community/")
