import json
import re
import secrets
import time

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import redirect_to_login
from django.core import signing
from django.core.exceptions import ValidationError as PhotoError
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, F, Max, OuterRef, Q, Subquery, Sum, TextField
from django.db.models.functions import Cast
from django.http import Http404, HttpResponse, JsonResponse
from django.middleware.csrf import get_token
from django.shortcuts import get_object_or_404 as get
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.crypto import salted_hmac
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_http_methods, require_POST
from jsonschema import ValidationError

from . import (
    alignments,
    catalog,
    cheers,
    community,
    cover_cache,
    covers,
    discovery,
    ingredients,
    intake,
    mail,
    media,
    memories,
    photo_revision,
    places,
    practice,
    protocol,
    safety,
    translations,
    vocabulary,
)
from .email_login import SignIn, challenge
from .forms import (
    HomeLocation,
    Recipe,
    RecorderForm,
    Reply,
    Review,
    Signup,
    initial,
    tag_values,
    warm_print,
)
from .models import Book, Confirmation, Family, Memory, Note, Page, SupportOrigin, Tribute
from .relationships import celebration
from .templatetags.words import say as t
from .templatetags.words import translation_languages


def me(r):
    return getattr(r.user, "family", None)


def visible(r):
    return Book.objects.filter(Q(public=True, hidden=False) | Q(family=me(r)))


def pages(r, b):
    qs = b.pages.all()
    return qs if b.family == me(r) else qs.filter(approved=True)


def read(r, pk, v=None):
    b = get(visible(r), pk=pk)
    qs = pages(r, b)
    p = get(qs, number=v) if v else qs.last()
    if not p:
        raise Http404
    return p


def register(r, form):
    from django.core.cache import cache

    # Only one concurrent submit may consume this challenge.
    if not cache.delete(challenge(r, form.instance.email)):
        form.add_error(
            "code", t("验证码错误或已过期，请重新核对。", "Check the code or request a new one.")
        )
        return False
    with transaction.atomic():
        user = form.save()
        family = Family.objects.create(
            manager=user,
            name=form.cleaned_data["family"],
            nickname=form.cleaned_data["nickname"],
            gender=form.cleaned_data["gender"],
            birth_decade=form.cleaned_data["birth_decade"],
            home_country=form.cleaned_data["country"],
            home_region=form.cleaned_data["region"],
        )
        Confirmation.record(family, "registration", family)
    r.session.pop("signup_nonce", None)
    login(r, user)
    return True


@sensitive_post_parameters()
def signup(r):
    # Preserve the exact public version a first-time visitor cooked from.
    target = r.GET.get("next", "")
    if not re.fullmatch(
        r"(?:/record/(?:\?(?:blank|import|manual)=1)?|/r/[0-9]+/v/[0-9]+/(?:\?write=(?:1|practice)#write|#star)?|/fork/[0-9]+/)",
        target,
    ):
        target = ""
    if r.user.is_authenticated:
        return redirect(target or "/")
    form = Signup(r.POST if r.method == "POST" else None, request=r)
    if r.method == "POST" and community.limited("signup:" + r.writer_key, 6, 3600):
        return HttpResponse(status=429)
    if r.method == "POST" and form.is_valid() and register(r, form):
        return redirect(target or "/record/")
    return render(r, "form.html", {"form": form, "signup_mode": True})


@login_required
def account(r):
    return render(r, "account.html")


@login_required
def mine(r):
    return redirect(me(r) or "/")


@transaction.atomic
def remove_star(family, book_id, membership=None):
    stars = Book.stars.through.objects.filter(book_id=book_id, family=family)
    if membership is not None:
        stars = stars.filter(pk=membership)
    if stars.delete()[0]:
        SupportOrigin.objects.filter(book_id=book_id, family=family).delete()


@login_required
@require_http_methods(["GET", "POST"])
def collection(r, agreements=False):
    family = me(r)
    if not family:
        raise Http404
    relation = Book.agreements if agreements else Book.stars
    own = relation.through.objects.filter(family=family).order_by("-pk")
    if r.method == "POST":
        key = r.POST.get("remove", "")
        if not re.fullmatch(r"[1-9][0-9]{0,17}", key):
            raise Http404
        # Use the original membership, so a stale form cannot undo a new choice.
        with transaction.atomic():
            row = get(own.select_for_update(), pk=key)
            if agreements:
                row.delete()
            else:
                remove_star(family, row.book_id, row.pk)
        return redirect(r.get_full_path())

    entries = Paginator(own, 18).get_page(r.GET.get("page"))
    # Page the viewer's own records first. A missing public card only allows removal.
    visible_pages = Page.objects.filter(book_id__in=[row.book_id for row in entries]).exclude(
        book__family_id__in=community.ignored(family)
    )
    latest = (
        catalog.current_pages(visible_pages)
        .select_related("book__family", "portrait")
        .annotate(shared_cover=F("portrait__memory__public"))
    )
    lookup = {page.book_id: page for page in latest}
    cards = list(lookup.values())
    covers.prepare(cards, r)
    for row in entries:
        row.card = lookup.get(row.book_id)
        if agreements and row.card:
            row.choice = alignments.selected(row.card.book.alignment)["name"]
    return render(
        r,
        "collection.html",
        dict(
            entries=entries,
            cards=cards,
            agreements=agreements,
            has_agreements=not agreements and family.agreed_recipes.exists(),
        ),
    )


def public_books(family):
    return family.books.filter(public=True, hidden=False, pages__approved=True).distinct()


def milestones(family, page=None):
    books = public_books(family)
    reports = Note.objects.filter(
        page__book__in=books, page__approved=True, hidden=False, kind="success"
    ).exclude(family=family)
    if page:
        reports = reports.filter(page=page)
        books = books.filter(pk=page.book_id)
    liked = SupportOrigin.objects.filter(book__in=books, book__stars=F("family")).exclude(
        family=family
    )
    codes = set(liked.values_list("country", flat=True).distinct())
    codes.update(
        reports.filter(share_origin=True)
        .exclude(country="")
        .order_by()
        .values_list("country", flat=True)
        .distinct()
    )
    shared_codes = sorted({places.canonical(c, "")[0] for c in codes} - {""})
    return dict(
        stars=books.annotate(
            total_stars=Count("stars", distinct=True, filter=~Q(stars=family))
        ).aggregate(total=Sum("total_stars"))["total"]
        or 0,
        success=reports.count(),
        latest_success=reports.select_related("page").order_by("-id").first(),
        places=shared_codes,
        reach=places.reach(shared_codes),
    )


def public_cover(page):
    return bool(
        page.approved
        and page.book.public
        and not page.book.hidden
        and page.photo
        and page.book.memories.filter(portrait_id=page.portrait_id, public=True).exists()
    )


def honor(r, pk, v=None):
    if v is None:
        family = get(Family, pk=pk)
        if not public_books(family).exists():
            raise Http404
        page = None
    else:
        page = get(
            Page.objects.select_related("book__family"),
            book_id=pk,
            number=v,
            approved=True,
            book__public=True,
            book__hidden=False,
        )
        family = page.book.family
    from . import posters

    if page and r.GET.get("art"):
        return posters.response(r, page)
    return render(
        r,
        "honor_page.html",
        dict(
            album=None if page else family,
            p=page,
            show_photo=page and public_cover(page),
            poster_info=posters.info(r, page) if page else None,
            tribute=page and Tribute.objects.filter(page=page, enabled=True).exists(),
            b=page.book if page else None,
            d=page.doc if page else None,
            owner=family == me(r),
            **milestones(family, page),
        ),
    )


def recreation(r, pk):
    note = get(
        Note.objects.select_related("page__book__family", "family"),
        pk=pk,
        kind__in=["success", "attempt"],
        hidden=False,
        page__approved=True,
        page__book__public=True,
        page__book__hidden=False,
    )
    translations.prepare(note.page, r)
    return render(
        r,
        "recreation.html",
        dict(
            note=note,
            p=note.page,
            can_thank=me(r) == note.page.book.family and not community.blocked(me(r), note.family),
        ),
    )


@login_required
def sent_letters(r):
    family = me(r)
    if not family:
        raise Http404
    replies = Paginator(
        Note.objects.filter(family=family).order_by("-thanked_at", "-pk"), 5
    ).get_page(r.GET.get("sent"))
    # A sender can withdraw their own words even when the source is no
    # longer readable. Only resolve titles and links from accessible pages.
    sources = (
        Page.objects.filter(
            pk__in=[n.page_id for n in replies if not n.hidden],
            approved=True,
            book__public=True,
            book__hidden=False,
        )
        .exclude(book__family_id__in=community.ignored(family))
        .select_related("book__family")
        .in_bulk()
    )
    for n in replies:
        source = sources.get(n.page_id) if not n.hidden else None
        if source:
            n.sent_title = source.doc.get("title")
            n.sent_family = source.book.family.name
            n.sent_link = (
                n.get_absolute_url()
                if n.kind in ("success", "attempt")
                else f"{source.get_absolute_url()}#letter-{n.pk}"
            )
    return render(r, "sent_letters.html", {"replies": replies})


@login_required
def album_settings(r, location_form=None, recorder_form=None):
    family = me(r)
    if not family:
        raise Http404
    return render(
        r,
        "album_settings.html",
        {
            "album": family,
            "recorder_form": recorder_form or RecorderForm(
                initial={key: getattr(family, key) for key in RecorderForm.base_fields}
            ),
            "location_form": location_form
            or HomeLocation(initial=dict(country=family.home_country, region=family.home_region)),
        },
    )


@login_required
@require_POST
@sensitive_post_parameters()
def save_recorder(r):
    family = me(r)
    if not family:
        raise Http404
    form = RecorderForm(r.POST)
    if not form.is_valid():
        return album_settings(r, recorder_form=form)
    Family.objects.filter(pk=family.pk).update(**form.cleaned_data)
    messages.success(r, t("记录者资料已保存。", "Recorder profile saved."))
    return redirect("album-settings")


@login_required
@require_POST
def home_location(r):
    family = me(r)
    if not family:
        raise Http404
    form = HomeLocation(r.POST)
    if not form.is_valid():
        return album_settings(r, location_form=form)
    family.home_country = form.cleaned_data["country"]
    family.home_region = form.cleaned_data["region"]
    family.save(update_fields=["home_country", "home_region"])
    return redirect("album-settings")


@login_required
@require_POST
def ai_training(r):
    family = me(r)
    if not family:
        raise Http404
    family.allow_ai_training = r.POST.get("allow_ai_training") == "on"
    family.save(update_fields=["allow_ai_training"])
    messages.success(r, t("AI 训练设置已保存。", "AI training preference saved."))
    return redirect(reverse("album-settings", fragment="ai-training"))


@login_required
@require_POST
def preferences(r):
    family = me(r)
    if not family:
        raise Http404
    raw = r.POST.get("ingredients")
    if raw is None or len(raw) > 1000:
        return HttpResponse(status=400)
    choices = vocabulary.split_tags(raw)
    if len(choices) > 20 or any(len(s) > 50 or not vocabulary.normalize(s) for s in choices):
        messages.error(
            r,
            t("最多 20 种食材，每项限 50 字。", "Enter up to 20 ingredients, 50 characters each."),
        )
        return redirect("album-settings")
    if safety.denied(choices, channel="preferences"):
        return HttpResponse(safety.message(), status=400)
    family.muted_ingredients = choices
    family.save(update_fields=["muted_ingredients"])
    return redirect("/")


def cook_shelf(pages, family, owner, has_public, cook):
    # Keep names like "123" as text, even when SQLite reads them from JSON.
    credit = Cast("doc__cook", TextField())
    pages = pages.annotate(credit=credit)
    names = set(pages.order_by().values_list("credit", flat=True).distinct())
    published = pages
    if owner and has_public:
        # A private revision may credit someone else. Retain the public cook's tab.
        published = catalog.current_pages(Page.objects.filter(book__family=family)).annotate(
            credit=credit
        )
        names.update(published.order_by().values_list("credit", flat=True).distinct())

    stats = public_books(family)
    if cook:
        pages = pages.filter(credit=cook)
        published = published.filter(credit=cook)
        stats = family.books.filter(pk__in=published.order_by().values("book_id"))
        if owner and has_public:
            # Prefer the draft if both versions carry the selected credit.
            extra = published.exclude(book_id__in=pages.order_by().values("book_id"))
            pages = pages | Page.objects.filter(pk__in=extra.values("pk"))
    return (
        pages,
        sorted(name for name in names if name),
        alignments.distribution(stats) if has_public else [],
    )


def shelf(r, pk=None):
    family = get(Family, pk=pk) if pk else None
    books = (
        visible(r).filter(family=family)
        if family
        else Book.objects.filter(public=True, hidden=False).exclude(
            family_id__in=community.ignored(me(r))
        )
    )
    if not family and me(r):
        books = ingredients.muted(books, me(r).muted_ingredients)
    if family and family != me(r) and not books.exists():
        raise Http404
    latest = Page.objects.filter(book_id=OuterRef("pk"))
    if not family or family != me(r):
        latest = latest.filter(approved=True)

    def selection(ids=None):
        selected = books if ids is None else books.filter(pk__in=ids)
        page_ids = selected.annotate(
            current_id=Subquery(latest.order_by("-number").values("id")[:1])
        ).values("current_id")
        return (
            Page.objects.filter(id__in=page_ids)
            .select_related("book__family", "portrait")
            .annotate(shared_cover=F("portrait__memory__public"))
            .order_by("-id")
        )

    draw_token = ""
    cooks = []
    has_public = bool(family and public_books(family).exists())
    alignment_stats = []
    if family:
        shelf_pages, cooks, alignment_stats = cook_shelf(
            selection(), family, family == me(r), has_public, r.GET.get("cook")
        )
        cards = Paginator(shelf_pages, 18).get_page(r.GET.get("page"))
    else:
        cards, draw_token = discovery.draw(r, books, selection)
    covers.prepare(cards, r)
    if family and family == me(r):
        drafts = [p for p in cards if not p.approved and p.book.public and not p.book.hidden]
        if drafts:
            published = dict(
                Page.objects.filter(book_id__in=[p.book_id for p in drafts], approved=True)
                .values("book_id")
                .annotate(number_visible=Max("number"))
                .values_list("book_id", "number_visible")
            )
            for page in drafts:
                page.public_number = published.get(page.book_id)
    return render(
        r,
        "shelf.html",
        dict(
            album=family,
            alignment_stats=alignment_stats,
            featured=alignments.featured(alignments.season()) if not family else [],
            owner=family and family == me(r),
            cards=cards,
            draw_token=draw_token,
            cooks=cooks,
            has_public=has_public,
            **(milestones(family) if has_public else {}),
        ),
    )


def letters(page):
    return page.notes.filter(hidden=False).select_related("family").order_by("-id")


def detail(r, pk, v=None, reply=None):
    p = read(r, pk, v)
    b = p.book
    owner = b.family == me(r)
    public = b.public and p.approved and not b.hidden
    versions = pages(r, b).only("book_id", "number", "approved").order_by("-number")
    ignored = community.ignored(me(r))
    # Keep the diff and the full letter on their original ingredient list.
    practice_versions = []
    if public and len(versions) > 1:
        practice_versions = (
            Note.objects.filter(
                page__book=b, page__approved=True, hidden=False, kind__in=("success", "attempt")
            )
            .exclude(page=p)
            .exclude(family_id__in=ignored)
            .values("page__number")
            .annotate(total=Count("pk"), newest=Max("pk"))
            .order_by("-page__number")
        )
    p.reader_target = translations.preferred(r)
    choice = r.GET.get("read")
    readings = (
        translations.readings(translations.lines(p.doc), translations.saved_bundle(p))
        if public and p.translations
        else {}
    )
    p.missing_translation = (
        public
        and p.reader_target != translations.primary(p.doc.get("language", ""))
        and p.reader_target not in readings
    )
    if choice != "original" and choice not in readings:
        choice = p.reader_target
    p.chosen = choice in readings
    translations.prepare(p, r, display=choice if p.chosen else None)
    displayed = p.localized if p.chosen else {}
    p.display_title = displayed.get(p.doc.get("title"), p.doc.get("title", ""))
    p.display_quote = displayed.get(p.doc.get("pride"), p.doc.get("pride", ""))
    shared = b.memories.filter(public=True) if public else b.memories.none()
    if owner and not public:
        shared = memories.family_items(b)
    show_photo = public_cover(p) or (p.photo and owner and not public)
    private_cover = (
        b.memories.filter(portrait_id=p.portrait_id, public=False, kind="photo").first()
        if owner and p.photo
        else None
    )
    attached = b.memories.filter(Q(step_page=p) | Q(ingredient_page=p))
    if not owner or public:
        attached = attached.filter(public=True)
    step_photos, ingredient_photos = {}, {}
    for item in attached:
        if item.ingredient_page_id == p.pk:
            ingredient_photos[item.ingredient_number] = item
        else:
            step_photos[item.step_number] = item

    def release_choices(photos):
        return [
            (n, item, memories.preview_token(r, item, p))
            for n, item in sorted(photos.items())
            if owner and not item.public
        ]

    from . import cooking, posters

    rule = (
        ingredients.assess(p.doc, p.translations) if owner and not public else ingredients.Rule.OK
    )
    blocked = community.blocked(me(r), b.family)
    reply = reply or Reply()
    if public and not owner and me(r):
        reply.prompt = practice.prompt(p)
        if not hasattr(reply, "diffs"):
            reply.diffs = practice.formset(p.doc)
    if owner:
        reply.fields["kind"].choices = [
            (value, label)
            for value, label in reply.fields["kind"].choices
            if value not in ("success", "attempt")
        ]
    return render(
        r,
        "book.html",
        dict(
            p=p,
            b=b,
            d=places.projected(p.doc),
            owner=owner,
            public=public,
            restriction=ingredients.notice(rule) if rule >= ingredients.Rule.PRIVATE else "",
            ingredient_check=ingredients.notice(rule) if rule == ingredients.Rule.CHECK else "",
            show_photo=show_photo,
            **(
                cooking.public_data(r, p, show_photo, allow_notes=not owner and not blocked)
                if public
                else {}
            ),
            practice_entry=not owner
            and (
                r.GET.get("write") == "practice"
                or hasattr(reply, "import_error")
                or hasattr(reply, "origin_mismatch")
            ),
            readings=readings,
            poster_info=posters.info(r, p) if public else None,
            tribute=public and Tribute.objects.filter(page=p, enabled=True).exists(),
            step_photos=step_photos,
            step_release=release_choices(step_photos),
            ingredient_photos=ingredient_photos,
            ingredient_release=[
                (n, p.doc["ingredients"][n - 1]["name"], item, token)
                for n, item, token in release_choices(ingredient_photos)
            ],
            # Only legacy album photos have no specific ingredient or revision.
            measure_photos=shared.filter(
                kind="measure", portrait__isnull=False, ingredient_number__isnull=True
            ),
            memories=shared.filter(step_page__isnull=True)
            .exclude(kind="measure")
            .exclude(portrait_id=p.portrait_id)
            if p.photo
            else shared.filter(step_page__isnull=True).exclude(kind="measure"),
            private_cover=private_cover,
            cover_token=memories.preview_token(r, private_cover, p)
            if private_cover and not public
            else None,
            correspondence=mail.between(me(r), b.family).first()
            if public and not owner and me(r)
            else None,
            reasons=mail.reasons(),
            gaps=intake.missing(p.doc),
            versions=versions,
            practice_versions=practice_versions,
            reply=reply,
            current=p == pages(r, b).last()
            or (owner and not public and community.cases(p).filter(state="cleared").exists()),
            notes=letters(p).exclude(family_id__in=ignored) if public else [],
            blocked=blocked,
            **(milestones(b.family, p) if public else {}),
            classification=alignments.selected(b.alignment),
            in_season=public and alignments.eligible(p),
            agreed=public and me(r) and b.agreements.filter(pk=me(r).pk).exists(),
            starred=b.stars.filter(pk=me(r).pk).exists() if me(r) else False,
            proposals=Book.objects.select_related("proposal", "family")
            .filter(
                parent__book=b,
                public=True,
                hidden=False,
                proposal__approved=True,
                proposal__book_id=F("pk"),
            )
            .exclude(family_id__in=community.ignored(me(r)))
            if owner
            else [],
        ),
    )


def import_problem(r, context, error):
    message = intake.feedback(r, context, error)
    messages.error(r, message)
    return render(r, "start.html", context)


def guest_review(r, doc, token, signup_form=None, login_form=None):
    return render(
        r,
        "review.html",
        dict(
            guest=True,
            doc=doc,
            device_copy=intake.device_copy(doc),
            entries=memories.extract(doc.copy()),
            gaps=intake.missing(doc),
            token=token,
            new_album=signup_form or Signup(),
            existing_album=login_form or SignIn(r, auto_id="login_%s"),
        ),
    )


GUEST_PREVIEW_SECONDS = 1800


def pending_previews(r):
    # Independent tabs share a browser session, never a document or its lifetime.
    bindings = r.session.get("guest_preview", {})
    now = time.time()
    if isinstance(bindings, str):
        # Pre-upgrade sessions had one binding. The signed token still sets expiry.
        return {bindings: now}
    return {
        key: issued for key, issued in bindings.items() if now - issued <= GUEST_PREVIEW_SECONDS
    }


@require_http_methods(["GET", "POST"])
@sensitive_post_parameters()
def start(r):
    # The return link in existing interviews is /start/#export-copy. Keep
    # fragments usable and never forward arbitrary query data to sign-in.
    if not getattr(settings, "LEGACY_GUEST_PREVIEW", False):
        if not r.user.is_authenticated:
            mode = next((k for k in ("blank", "import", "manual") if k in r.GET), "")
            if r.method == "POST":
                mode = "import"
            return redirect_to_login("/record/" + (f"?{mode}=1" if mode else ""))
        if r.method == "GET":
            if "blank" in r.GET or "manual" in r.GET:
                return redirect("/record/?blank=1" if "blank" in r.GET else "/record/?manual=1")
            return render(r, "start.html", intake.instructions(r))
    context = intake.instructions(r)
    if r.method == "GET":
        return render(r, "start.html", context)
    if community.limited("preview:" + r.writer_key, 20, 600):
        return HttpResponse(status=429)
    try:
        doc = intake.unpack(intake.read_input(r))
    except (ValueError, KeyError, TypeError, ValidationError, RecursionError) as error:
        return import_problem(r, context, error)
    if safety.denied(doc, channel="guest"):
        messages.error(r, safety.message())
        return render(r, "start.html", context)
    if ingredients.assess(doc) == ingredients.Rule.REJECT:
        messages.error(r, ingredients.notice(ingredients.Rule.REJECT))
        return render(r, "start.html", context)
    if r.user.is_authenticated:
        # A guest may have signed in on another tab while interviewing.
        if not me(r):
            raise Http404
        return album_review(r, doc)
    # Only random identifiers and timestamps live in the session.
    binding = secrets.token_urlsafe(32)
    r.session["guest_preview"] = {**pending_previews(r), binding: time.time()}
    token = signing.dumps([binding, doc], salt="guest-preview", compress=True)
    return guest_review(r, doc, token)


@sensitive_post_parameters()
@require_http_methods(["GET", "POST"])
def keep_preview(r):
    family = me(r) if r.user.is_authenticated else None
    pending = pending_previews(r)
    if r.method == "GET":
        # Login rotates CSRF but preserves this guest session. Never return the document.
        if family and pending:
            return JsonResponse({"album": family.pk, "name": family.name})
        return JsonResponse({})
    token = r.POST.get("guest_token", "")
    try:
        binding, doc = signing.loads(token, salt="guest-preview", max_age=GUEST_PREVIEW_SECONDS)
        if binding not in pending:
            raise signing.BadSignature
        if r.user.is_authenticated and not (
            family and r.POST.get("enter") == "continue" and r.POST.get("album") == str(family.pk)
        ):
            raise signing.BadSignature
    except (signing.BadSignature, ValueError):
        messages.error(
            r,
            t(
                "预览已过期，请重新粘贴或上传。",
                "Preview expired. Paste or upload the reply again.",
            ),
        )
        return redirect("/start/")
    try:
        doc = intake.edited(r, doc)
    except (ValueError, KeyError, TypeError, ValidationError, RecursionError):
        messages.error(r, t("请核对修改的内容。", "Check your edits."))
        return guest_review(r, doc, token)
    if safety.denied(doc, channel="guest") or ingredients.assess(doc) == ingredients.Rule.REJECT:
        messages.error(r, safety.message())
        return redirect("/start/?import=1")
    if "edited_recipe" in r.POST:
        token = signing.dumps([binding, doc], salt="guest-preview", compress=True)
    if r.user.is_authenticated:
        return continue_preview(r, pending, binding, doc)
    if r.POST.get("enter") == "signup":
        if community.limited("signup:" + r.writer_key, 6, 3600):
            return HttpResponse(status=429)
        form = Signup(r.POST, request=r)
        if not form.is_valid() or not register(r, form):
            return guest_review(r, doc, token, signup_form=form)
    elif r.POST.get("enter") == "login":
        form = SignIn(r, data=r.POST, auto_id="login_%s")
        if not form.is_valid():
            return guest_review(r, doc, token, login_form=form)
        login(r, form.get_user())
    else:
        return HttpResponse(status=400)
    return continue_preview(r, pending, binding, doc)


def continue_preview(r, pending, binding, doc):
    del pending[binding]
    if pending:
        r.session["guest_preview"] = pending
    else:
        r.session.pop("guest_preview", None)
    return album_review(r, doc)


def album_review(r, doc):
    return render(
        r,
        "review.html",
        dict(
            doc=doc,
            entries=memories.extract(doc.copy()),
            gaps=intake.missing(doc),
            form=Review(initial=tag_values(doc), recipe=doc),
            token=intake.seal(r, doc, 0, path="/record/"),
            resume=True,
        ),
    )


def save_photo(family, value, warm=False):
    if isinstance(value, str):
        return media.claim(family, value)
    return media.fallback(family, value, warm_print(value) if warm else None)


@sensitive_post_parameters()
@require_http_methods(["GET", "POST"])
def resume_login(r):
    if r.method == "GET":
        return JsonResponse({"csrf": get_token(r)})
    try:
        owner, _, _, _, _ = intake.signed_preview(r.POST.get("preview", ""))
    except (signing.BadSignature, ValueError):
        return JsonResponse({"expired": True}, status=400)
    if r.user.is_authenticated and r.user.pk != owner:
        return JsonResponse({"different": True}, status=409)
    form = SignIn(r, data=r.POST)
    if not form.is_valid() or form.get_user().pk != owner:
        return JsonResponse({"invalid": True}, status=400)
    login(r, form.get_user())
    return JsonResponse({"csrf": get_token(r)})


def saved_page(page, asynchronous):
    if asynchronous:
        return JsonResponse({"saved": page.get_absolute_url()})
    return redirect(page)


def review_document(r, context, doc, base):
    compare = context["prev"] or context["parent"]
    if context["prev"] and not context["branch"] and (doc.get("story") or doc.get("memories")):
        context["family_story"] = memories.family_items(context["b"]).filter(portrait=None).first()
    if not context["form"].is_bound:
        context["form"].initial.update(tag_values(doc))
        context["form"].offer_missing(doc)
    if context["branch"]:
        base = [base, context["source"].pk]
    return render(
        r,
        "review.html",
        {
            **context,
            "doc": doc,
            "entries": memories.extract(doc.copy()),
            "changes": intake.changes(compare.doc, doc) if compare else [],
            "before_family": compare.book.family if compare else None,
            "after_family": context["branch"].family if context["branch"] else me(r),
            "gaps": intake.missing(doc),
            "token": r.POST.get("preview") or intake.seal(r, doc, base),
        },
    )


def added_identity(data):
    return {
        key: data["missing_" + key]
        for key in ("title", "cook", "language")
        if data.get("missing_" + key)
    }


def save_fingerprint(r, submission, data):
    # A retry must match all choices, including the recorder's own words.
    additions = added_identity(data)
    return salted_hmac(
        "private-save",
        json.dumps(
            [
                submission.hex,
                data["pride"],
                data["warm"],
                data["remove"],
                r.POST.get("photo_key", ""),
                data["relation"],
                data["festivals"],
                data["alignment"] or Book.Alignment.GOOD,
                *r.POST.getlist("confirmed_highlights"),
                *[
                    {"share": key}
                    for key in ("publish_recipe", "publish_memories")
                    if r.POST.get(key) == "on"
                ],
                *([{"edit": r.POST["edited_recipe"]}] if "edited_recipe" in r.POST else []),
                *({"translations": v} for v in r.POST.getlist("editor_translations")),
                *({"reply": v} for v in r.POST.getlist("translation_reply") if v),
                *({"prior": v} for v in r.POST.getlist("prior_photo")),
                *({"story": v} for v in r.POST.getlist("story_edit")),
                *({"memory": v} for v in r.POST.getlist("memory_change")),
                *({"family_photo": v} for v in r.POST.getlist("family_photo")),
                *r.POST.getlist("step_photo"),
                *({"ingredient": value} for value in r.POST.getlist("ingredient_photo")),
                # Preserve receipts for earlier clients and skipped fields.
                *([additions] if additions else []),
                *(
                    [data["country"], data["region"], data["no_region"]]
                    if data.get("country")
                    else []
                ),
            ]
        ),
        algorithm="sha256",
    ).hexdigest()


def adaptation_receipt(r, family):
    # A successful merge consumes the offer. A fork's source can also be
    # withdrawn after saving. Return only the caller's already saved receipt.
    try:
        _, doc, submission = intake.open_preview(r)
    except (signing.BadSignature, ValueError, TypeError, KeyError):
        return None
    previous = Page.objects.filter(submission=submission, book__family=family).first()
    if not previous:
        return None
    form = Review(r.POST, recipe=doc)
    if (
        not r.FILES
        and form.is_valid()
        and previous.submitted_values == save_fingerprint(r, submission, form.cleaned_data)
    ):
        return saved_page(previous, True)
    return JsonResponse({"existing": previous.get_absolute_url()}, status=409)


@login_required
@sensitive_post_parameters()
def edit(r, pk=None, fork=None, proposal=None):
    family = me(r)
    if not family:
        raise Http404
    asynchronous = r.headers.get("X-Album-Save") == "preview" and "preview" in r.POST
    if asynchronous and (proposal or fork):
        receipt = adaptation_receipt(r, family)
        if receipt is not None:
            return receipt
    b = get(Book, family=family, pk=pk) if pk else None
    prev = b.latest if b else None
    parent = (
        get(Page, pk=fork, approved=True, book__public=True, book__hidden=False) if fork else None
    )
    branch = (
        get(
            Book,
            pk=proposal,
            parent__book=b,
            public=True,
            hidden=False,
            proposal__approved=True,
            proposal__book_id=F("pk"),
        )
        if proposal and b
        else None
    )
    source = branch.proposal if branch else parent or prev
    data = initial(source.doc) if source else {"language": r.LANGUAGE_CODE}
    if parent:
        data.update(
            relation="",
            festivals="",
            cook="",
            language="",
            country="",
            region="",
            city="",
            no_region=False,
        )
    if parent and community.blocked(family, parent.book.family):
        raise Http404
    if branch and community.blocked(family, branch.family):
        raise Http404
    if branch:
        if r.method == "POST" and r.POST.get("proposal", str(source.pk)) != str(source.pk):
            return HttpResponse(
                t("建议已更新，请重新核对。", "Proposal changed. Review again."), status=409
            )
        # Adopt only the submitted method and its language. Preserve the
        # recipient's credit and origin. Never copy album data or pride.
        method = {k: source.doc[k] for k in (*intake.METHOD_FIELDS, "language") if k in source.doc}
        identity = {k: prev.doc[k] for k in ("cook", "country", "region", "city", "no_region")}
        proposal_doc = dict(**method, **identity, pride="", story="")
        for tag in ("relation", "festivals"):
            if tag in prev.doc:
                proposal_doc[tag] = prev.doc[tag]
        data = initial(proposal_doc)
    data.update(pride="", story="")
    data.update(base=prev.number if prev else 0, warm=prev.warm if prev else True)
    context = dict(
        b=b, source=source, branch=branch, parent=parent, prev=prev, **intake.instructions(r)
    )
    if parent:
        intake.adaptation(parent.doc, context)
    if prev and not branch:
        context.update(intake.follow_up(prev.doc, context["prompt"]))
    base = data["base"]
    photo_keys = {}
    family_keys = []
    submission = None
    submitted_values = ""
    context["form"] = Review(initial=data)
    if r.method == "GET" and "manual" in r.GET:
        if not source:
            return redirect(r.path + "?blank=1")
        if prev and not branch:
            return redirect(r.path + "?revise=1")
        if parent:
            draft = {
                **intake.blank(),
                **{key: parent.doc[key] for key in intake.METHOD_FIELDS if key in parent.doc},
            }
            return review_document(r, context, draft, base)
        return review_document(r, context, proposal_doc, base)
    if prev and not branch and "revise" in r.GET:
        items = memories.family_items(b)
        context["family_story"] = items.filter(portrait__isnull=True).first()
        context["family_photos"] = items.filter(portrait__isnull=False)
        context["revising"] = True
        if prev.translations:
            context["editor_translations"] = translations.editor_data(prev)
        context["prior_photos"] = photo_revision.previews(r, prev)
        context["form"].initial["pride"] = prev.doc.get("pride", "")
        if r.method == "GET":
            # Only this family's latest recipe. Memories, photos and handwritten
            # praise have separate controls and never enter the editable payload.
            doc = {**intake.blank(), **prev.doc}
            for key in ("pride", "story", "memories"):
                doc.pop(key, None)
            return review_document(r, context, doc, base)
    if r.method == "GET" and "blank" in r.GET and not source:
        return review_document(r, context, intake.blank(), base)
    if r.method == "GET":
        if branch and "import" not in r.GET:
            return review_document(r, context, proposal_doc, base)
        return render(r, "start.html", context)
    if r.method == "POST" and ("import" in r.POST or "preview" in r.POST):
        try:
            if "preview" in r.POST:
                base, doc, submission = intake.open_preview(r)
                if branch:
                    if not isinstance(base, list) or base[1] != source.pk:
                        return HttpResponse(
                            t("建议已更新，请重新核对。", "Proposal changed. Review again."),
                            status=409,
                        )
                    base = base[0]
                form = Review(r.POST, r.FILES, initial=data, recipe=doc)
                try:
                    doc = intake.edited(r, doc)
                except (ValueError, KeyError, TypeError, ValidationError, RecursionError):
                    error = t(
                        "请核对食材、用量、步骤和亮点。",
                        "Check ingredients, amounts, steps and highlights.",
                    )
                    if asynchronous:
                        return JsonResponse({"error": error}, status=400)
                    messages.error(r, error)
                    return review_document(r, context, doc, base)
            else:
                previous = prev.doc if prev and not branch else None
                doc = intake.unpack(intake.read_input(r), previous=previous)
                if previous:
                    # A row photo is reusable only when the same row survived the import.
                    context["prior_photos"] = []
                    for item in photo_revision.previews(r, prev):
                        key, index = item["slot"] + "s", item["number"] - 1
                        if index < len(doc[key]) and previous[key][index] == doc[key][index]:
                            context["prior_photos"].append(item)
        except (
            signing.BadSignature,
            ValueError,
            KeyError,
            TypeError,
            ValidationError,
            RecursionError,
        ) as error:
            if asynchronous:
                return JsonResponse({"expired": True}, status=400)
            return import_problem(r, context, error)
        error = ""
        if safety.denied(doc, channel="import"):
            error = safety.message()
        elif ingredients.assess(doc) == ingredients.Rule.REJECT:
            error = ingredients.notice(ingredients.Rule.REJECT)
        if error:
            if asynchronous:
                return JsonResponse({"error": error}, status=400)
            messages.error(r, error)
            return render(r, "start.html", context)
        if "preview" not in r.POST:
            return review_document(r, context, doc, base)
        if not form.is_valid():
            if asynchronous:
                return JsonResponse({"error": next(iter(form.errors.values()))[0]}, status=400)
            return review_document(r, {**context, "form": form}, doc, base)
        d = form.cleaned_data
        if d.get("country") and "edited_recipe" not in r.POST:
            doc.update({key: d[key] for key in ("country", "region", "no_region")})
        doc["pride"] = d["pride"]
        form.apply_tags(doc)
        additions = added_identity(d)
        if safety.denied(
            [d["pride"], doc.get("relation"), doc.get("festivals"), *additions.values()],
            channel="review",
        ):
            if asynchronous:
                return JsonResponse({"error": safety.message()}, status=400)
            form.add_error(None, safety.message())
            return review_document(r, {**context, "form": form}, doc, base)
        doc.update(additions)
        for slot in ("step", "ingredient"):
            for entry in r.POST.getlist(f"{slot}_photo"):
                position, _, key = entry.partition(":")
                number = int(position) if re.fullmatch("[1-9][0-9]{0,2}", position) else 0
                if (
                    not 1 <= number <= len(doc.get(slot + "s", []))
                    or not key
                    or (slot, number) in photo_keys
                    or len(photo_keys) + bool(d["image"]) >= 10
                ):
                    return JsonResponse(
                        {"error": t("请重新选图", "Reselect the photo")},
                        status=400,
                    )
                photo_keys[slot, number] = key
        family_keys = r.POST.getlist("family_photo")
        if len(photo_keys) + len(family_keys) + bool(d["image"]) > 10:
            return JsonResponse(
                {"error": t("一次最多 10 张，共 10 MB。", "Up to 10 photos, 10 MB total.")},
                status=400,
            )
        submitted_values = save_fingerprint(r, submission, d)
    else:
        form = Recipe(r.POST, r.FILES, initial=data) if r.method == "POST" else Recipe(initial=data)
        if not form.is_valid():
            return render(r, "edit.html", {**context, "form": form})
        d = form.cleaned_data
        doc = form.document()
        if safety.denied(doc, channel="manual"):
            form.add_error(None, safety.message())
            return render(r, "edit.html", {**context, "form": form})
        if ingredients.assess(doc) == ingredients.Rule.REJECT:
            form.add_error(None, ingredients.notice(ingredients.Rule.REJECT))
            return render(r, "edit.html", {**context, "form": form})
        base = d["base"]
    with transaction.atomic():
        # SQLite uses BEGIN IMMEDIATE. Check before claiming photos or creating
        # memories, even when a retry is for a now superseded revision.
        if submission:
            previous = Page.objects.filter(submission=submission, book__family=family).first()
            if previous:
                if asynchronous and not r.FILES and previous.submitted_values == submitted_values:
                    return saved_page(previous, True)
                if asynchronous:
                    return JsonResponse({"existing": previous.get_absolute_url()}, status=409)
                return HttpResponse(
                    t("这份预览已经保存。", "This preview was already saved."), status=409
                )
        if b:
            b = get(Book, family=family, pk=b.pk)
        if base != data["base"] or (b and base != b.pages.count()):
            return HttpResponse(t("版本已变更", "Version changed"), status=409)
        if parent or branch:
            # Recheck visibility and provenance in the write transaction.
            current = get(Page, pk=source.pk, approved=True, book__public=True, book__hidden=False)
            if community.blocked(family, current.book.family):
                raise Http404
            if branch and current.book.proposal_id != source.pk:
                return HttpResponse(
                    t("建议已更新，请重新核对。", "Proposal changed. Review again."), status=409
                )
        publish = r.POST.get("publish_recipe") == "on"
        bundle = {}
        story_reply = None
        if "editor_translations" in r.POST or r.POST.get("translation_reply"):
            try:
                if "editor_translations" in r.POST:
                    bundle = translations.editor_bundle(r.POST["editor_translations"], doc)
                    if r.POST.get("publish_memories") == "on":
                        story_reply = translations.editor_story(
                            r.POST["editor_translations"], doc, bundle
                        )
                else:
                    bundle = translations.validate_bundle(r.POST["translation_reply"], doc)
            except (ValueError, RecursionError):
                error = t(
                    "请补全译文并保留原文的数字和单位，或移除该译文。",
                    "Complete the translation and keep numbers and units unchanged, or remove this translation.",
                )
                return JsonResponse({"error": error}, status=400)
            if safety.denied(bundle, channel="translation") or (
                story_reply and community.risk(story_reply[1])
            ):
                return JsonResponse({"error": safety.message()}, status=400)
            if ingredients.assess(doc, bundle) == ingredients.Rule.REJECT:
                return JsonResponse(
                    {"error": ingredients.notice(ingredients.Rule.REJECT)}, status=400
                )
        previous_cover = prev and prev.photo and not d["remove"] and not d["image"]
        reuse_private = previous_cover and not prev.portrait.memory.public
        gaps = intake.missing(doc) if publish else []
        if publish and translations.needs_english(doc, bundle):
            gaps.append(english_required())
        if publish and not (d["image"] or previous_cover):
            gaps.append(t("大厨和菜品的合照", "Photo of the cook with the dish"))
        if gaps:
            error = t("发布必填", "Required to publish") + " · " + "、".join(gaps)
            return (
                JsonResponse({"error": error}, status=400)
                if asynchronous
                else HttpResponse(error, status=400)
            )
        if not (
            d["image"]
            or previous_cover
            or any(v for k, v in doc.items() if k not in ("language", "no_region"))
            or family_keys
            or context.get("revising")
            and memories.family_items(b).exists()
        ):
            return JsonResponse(
                {"error": t("请先写下家人署名、故事或菜名。", "Add a name, story or dish.")},
                status=400,
            )
        try:
            edits = memories.editor_changes(r, b if not branch else None)
        except PhotoError as exc:
            return JsonResponse({"error": exc.messages[0]}, status=400)
        if edits is None:
            return HttpResponse(status=409)
        if story_reply or (publish and bundle and r.POST.get("publish_memories") == "on"):
            prior = b.memories.select_for_update().filter(portrait=None).first() if b else None
            text = prior.text if prior else ""
            selected = bool(prior and prior.public)
            if prior:
                for item, action, changed in edits:
                    if item == prior:
                        selected = action == "public"
                        text = changed
            else:
                fragments = memories.extract(doc.copy())
                text = "\n\n".join(e["text"].strip() for e in fragments if e["text"].strip())
                selected = bool(text)
            available = {}
            if prior and prior.text == text:
                available = translations.readings([text], prior.translations)
            if story_reply:
                source, values, identity = story_reply
                expected = f"{prior.pk}:{prior.revision}" if prior else None
                if identity != expected or source != text.replace("\r\n", "\n"):
                    return HttpResponse(status=409)
                available.update(values)
            if publish and selected and not bundle.keys() <= available.keys():
                return JsonResponse(
                    {
                        "error": t(
                            "请补上公开家庭记忆的译文。",
                            "Include the public family story in the translation.",
                        )
                    },
                    status=400,
                )
        try:
            image = d["image"]
            new_photo = media.claim(family, image) if isinstance(image, str) and image else None
            if image and not new_photo:
                new_photo = save_photo(family, image, d["warm"])
            images = {row: media.claim(family, key) for row, key in photo_keys.items()}
            family_photos = [media.claim(family, key) for key in family_keys]
            inherited = photo_revision.carry(r, prev, doc, images) if prev and not branch else {}
            images.update({row: value[0] for row, value in inherited.items()})
            if publish and reuse_private:
                new_photo = photo_revision.copy_photo(family, prev.portrait)
        except PhotoError as error:
            transaction.set_rollback(True)
            if asynchronous:
                return JsonResponse({"error": error.messages[0], "reselect": True}, status=400)
            return HttpResponse(error.messages[0], status=400)
        if not b:
            b = Book.objects.create(
                family=family, parent=parent, alignment=d["alignment"] or Book.Alignment.GOOD
            )
        elif publish and d["alignment"] and b.alignment != d["alignment"]:
            b.alignment = d["alignment"]
            b.save(update_fields=["alignment"])
            b.agreements.clear()
        portrait_id = prev.portrait_id if prev and not d["remove"] else None
        created = [b.memories.create(kind="photo", portrait=photo) for photo in family_photos]
        if new_photo:
            portrait_id = new_photo.pk
            cover_item = b.memories.create(kind="photo", portrait_id=portrait_id)
            if not publish:
                created.append(cover_item)
        created.extend(memories.attach(r, b, memories.extract(doc)))
        credits = list(prev.credits) if prev else []
        if parent or branch:
            for entry in [credit(r, source), *source.credits]:
                if entry not in credits:
                    credits.append(entry)
        page = Page.objects.create(
            submission=submission,
            submitted_values=submitted_values,
            translations=bundle,
            credits=credits,
            book=b,
            number=base + 1,
            doc=doc,
            portrait_id=portrait_id,
            warm=d["warm"],
            merged=source if branch else None,
        )
        selected_photos = []
        for (slot, number), photo in images.items():
            item = b.memories.create(
                kind="measure" if slot == "ingredient" else "photo",
                portrait=photo,
                **{f"{slot}_page": page, f"{slot}_number": number},
            )
            if (slot, number) not in inherited:
                created.append(item)
            elif inherited[slot, number][1]:
                selected_photos.append(item)
        if branch:
            branch.proposal = None
            branch.save(update_fields=["proposal"])
        published = None
        if publish:
            if not b.hidden and not community.limited(f"contribute:{family.pk}", 30, 600):
                published = publish_recipe(r, page, from_editor=True)
            if not page.approved:
                messages.info(r, t("菜谱已私藏", "Recipe saved privately"))
        if page.portrait_id or (prev and prev.portrait_id):
            cover_cache.after_change(b.pk)
        memories.apply_editor_changes(r, edits, published=page.approved)
        if story_reply:
            text, values, identity = story_reply
            item = b.memories.select_for_update().filter(portrait=None).first()
            if (
                item
                and item.text.replace("\r\n", "\n") == text
                and (item in created or identity and (page.approved or not item.public))
            ):
                merged = {**item.translations, **values}
                if merged != item.translations:
                    item.translations = merged
                    item.revision += 1
                    item.save(update_fields=["translations", "revision"])
                    for new in created:
                        if new == item:
                            new.refresh_from_db()
        memories.share_new(r, b, created, allowed=page.approved)
        memories.share_new(r, b, selected_photos, allowed=page.approved, selected=True)
        if page.approved:
            return JsonResponse({"saved": published.url}) if asynchronous else published
    return saved_page(page, asynchronous)


def delete_letter(request, note):
    photo = note.picture
    community.close_submission(request, note)
    Confirmation.record(note.family, "letter-deleted", note)
    if photo:
        Confirmation.record(note.family, "photo-withdrawn", photo)
    note.delete()
    if photo:
        media.retire_unused(photo)


@login_required
@require_POST
@transaction.atomic
def remove_sent_letter(r, pk):
    family = me(r)
    if not family:
        raise Http404
    note = get(Note.objects.select_for_update(), pk=pk, family=family)
    delete_letter(r, note)
    messages.success(r, t("来信已删除。", "Letter deleted."))
    sent = r.POST.get("sent", "")
    number = sent if re.fullmatch("[1-9][0-9]{0,8}", sent) else "1"
    return redirect(f"/inbox/sent/?sent={number}#my-letters")


def english_required():
    return t("请添加英文译文后发布。", "Add an English translation to publish.")


def publish_recipe(r, p, *, from_editor=False):
    b, f = p.book, p.book.family
    pride = p.doc.get("pride", "").strip() or r.POST.get("pride", "").strip()
    if not p.photo or not pride or len(pride) > 180 or "\x00" in pride:
        return redirect(p)
    with transaction.atomic():
        if not p.doc.get("pride"):
            p.doc["pride"] = pride
            p.translations = {}
        try:
            places.apply(p.doc)
            protocol.parse(json.dumps({"format": "mama/1", "recipe": p.doc}))
        except (ValueError, ValidationError):
            return HttpResponse(t("请重新核对文档格式。", "Check the document format."), status=400)
        if translations.needs_english(p.doc, p.translations):
            messages.error(r, english_required())
            return redirect(p)
        if intake.missing(p.doc):
            return redirect(p)
        rule = ingredients.assess(p.doc, p.translations)
        if rule >= ingredients.Rule.PRIVATE:
            messages.error(r, ingredients.notice(rule))
            return redirect(p)
        if safety.denied([p.doc, p.translations, p.credits], channel="publish"):
            messages.error(r, safety.message())
            return redirect(p)
        p.save(update_fields=["doc", "translations"])
        cover = (
            b.memories.select_for_update().filter(portrait_id=p.portrait_id, kind="photo").first()
        )
        if not cover or (not from_editor and not cover.public and "cover_release" not in r.POST):
            return redirect(p)
        selected_photos = []
        if not from_editor:
            if "cover_release" in r.POST:
                if p.photo:
                    cover = (
                        b.memories.select_for_update()
                        .filter(portrait_id=p.portrait_id, kind="photo", public=False)
                        .first()
                    )
                if not cover or not memories.matches(r, r.POST["cover_release"], cover, p):
                    messages.error(
                        r,
                        t(
                            "照片预览已变化或过期。还没发布，请重新核对。",
                            "Photo preview changed or expired. Nothing was published. Please review again.",
                        ),
                    )
                    return redirect(p)
            for slot in ("step", "ingredient"):
                tokens = r.POST.getlist(f"{slot}_release")
                if not tokens:
                    continue
                candidates = list(
                    b.memories.select_for_update().filter(public=False, **{f"{slot}_page": p})
                )
                for token in tokens:
                    item = next((m for m in candidates if memories.matches(r, token, m, p)), None)
                    if not item:
                        messages.error(
                            r,
                            t(
                                "照片预览已变化或过期。还没发布，请重新核对。",
                                "Photo preview changed or expired. Nothing was published. Please review again.",
                            ),
                        )
                        return redirect(p)
                    candidates.remove(item)
                    selected_photos.append(item)
        Confirmation.record(f, "recipe", p)
        if community.gate(r, p):
            return redirect(p)
        # Check the cover before making this version visible. Never publish a
        # text-only recipe if the photograph is held for moderation.
        if not cover.public and community.gate(r, cover):
            return redirect(p)
        if not b.public:
            b.hide_memories()
        p.approved = True
        p.save(update_fields=["approved"])
        b.public = True
        b.save(update_fields=["public"])
        if not cover.public:
            Confirmation.record(f, "photo-public", cover.portrait)
            cover.public = True
            cover.revision += 1
            cover.save(update_fields=["revision", "public"])
        for item in selected_photos:
            if not memories.release(r, item):
                messages.info(r, t("有照片仍在私藏。", "Some photos are still private."))
        if not from_editor:
            cover_cache.after_change(b.pk)
        if Family.objects.filter(pk=f.pk, has_published=False).update(has_published=True):
            r.session["first_publication"] = p.pk
            return redirect("celebrate", pk=b.pk, v=p.number)
        messages.success(r, t("已发布", "Published"))
    return redirect(p)


@require_POST
@login_required
@transaction.atomic
def action(r, pk, v):
    p = read(r, pk, v)
    b, f = p.book, me(r)
    if not f:
        raise Http404
    a = r.POST.get("action")
    if a in ("publish", "note", "practice") and community.limited(f"contribute:{f.pk}", 30, 600):
        return HttpResponse(status=429)
    if a in ("star", "propose", "note", "practice") and community.blocked(f, b.family):
        raise Http404
    if a == "classify":
        if b.family != f:
            raise Http404
        choice = r.POST.get("alignment")
        if choice not in Book.Alignment.values:
            return HttpResponse(status=400)
        if b.alignment != choice:
            b.alignment = choice
            b.save(update_fields=["alignment"])
            b.agreements.clear()
        return redirect(p)
    if b.family == f:
        if a == "withdraw":
            with transaction.atomic():
                b.public = False
                b.proposal = None
                b.save(update_fields=["public", "proposal"])
                Tribute.objects.filter(page__book=b).update(enabled=False)
                b.pages.update(approved=False)
                cover_cache.after_change(b.pk)
                b.hide_memories()
                for case in b.report_set.filter(kind="page", state__in=["held", "appealed"]):
                    community.audit(case, r, "removed" if case.decision else "cancelled")
                mail.Correspondence.objects.filter(page__book=b, state="pending").update(
                    state="closed"
                )
            return redirect(b)
        if (
            a == "publish"
            and not b.hidden
            and not p.approved
            and (b.latest == p or community.cases(p).filter(state="cleared").exists())
        ):
            return publish_recipe(r, p)
    if not b.public or not p.approved or b.hidden:
        raise Http404
    if a in ("agree", "unagree"):
        if b.family == f:
            raise Http404
        if a == "unagree":
            b.agreements.remove(f)
        else:
            if community.blocked(f, b.family) or not alignments.eligible(p):
                raise Http404
            if r.POST.get("alignment") != b.alignment:
                return HttpResponse(
                    t("判定已变，请刷新。", "The classification changed. Refresh to review."),
                    status=409,
                )
            b.agreements.add(f)
        return redirect(p)
    if a in ("thanks", "undo-thanks"):
        if f != b.family or not r.POST.get("id", "").isdecimal():
            raise Http404
        item = get(letters(p), pk=r.POST["id"], kind__in=["success", "attempt"])
        if a == "thanks":
            if item.family_id == f.pk or community.blocked(f, item.family):
                raise Http404
            Note.objects.filter(pk=item.pk, thanked_at=None).update(thanked_at=timezone.now())
        else:
            Note.objects.filter(pk=item.pk).update(thanked_at=None)
        return redirect(item)
    if a == "star" and b.family != f:
        with transaction.atomic():
            _, created = Book.stars.through.objects.get_or_create(book=b, family=f)
            if created and f.home_country:
                SupportOrigin.objects.create(book=b, family=f, country=f.home_country)
        return cheers.respond(r, p, f, created=created)
    elif a == "unstar":
        remove_star(f, b.pk)
        return cheers.respond(r, p, f)
    elif a == "propose" and b.family == f and b.parent_id:
        if community.blocked(f, b.parent.book.family):
            raise Http404
        b.proposal = p
        b.save(update_fields=["proposal"])
        messages.success(
            r,
            t(
                "已把第 {version} 版的做法捎给原家庭。",
                "Version {version} shared with the original family.",
            ).format(version=p.number),
        )
    elif a == "practice":
        if b.family == f:
            raise Http404
        try:
            raw = intake.read_input(r)
            values, items = practice.parse(raw, p)
        except practice.OriginMismatch as error:
            # A row number only means something in its original ingredient list.
            # Never look up an unrelated book or suggest changing IDs in chat.
            form = Reply()
            form.origin_mismatch = True
            if error.version:
                original = pages(r, b).filter(number=error.version).first()
                if original:
                    form.original_page = original
                    form.original_reply = raw
        except (ValueError, RecursionError) as error:
            form = Reply()
            form.import_error = t(
                "请粘贴一份完整回复，或上传 500 KB 以内的文本。",
                "Paste one complete reply or upload a text file up to 500 KB.",
            )
            hint = (
                intake.repair_hint(error)
                if isinstance(error, (json.JSONDecodeError, protocol.FieldError, UnicodeError))
                else ""
            )
            form.repair = practice.correction(hint or form.import_error)
        else:
            if safety.denied([values, items], channel="practice_import"):
                messages.error(r, safety.message())
                return redirect(p)
            form = Reply(initial=values)
            form.diffs = practice.formset(p.doc, initial=items)
            form.preview = True
            form.preview_fields = [
                form[k] for k in ("source", "substitutions", "changes", "effect", "problems")
            ]
        return detail(r, pk, v, form)
    elif a == "note":
        form = Reply(r.POST, r.FILES)
        has_rows = any(k.startswith("diff-") for k in r.POST)
        form.diffs = practice.formset(p.doc, r.POST if has_rows else None)
        valid = form.is_valid()
        if has_rows and not form.diffs.is_valid():
            form.add_error(None, t("请检查食材变化。", "Check the ingredient changes."))
        if not valid or form.errors:
            return detail(r, pk, v, form)
        d = form.cleaned_data
        details = practice.collect(form)
        if safety.denied(
            [details, d["result"], d["changes"], d["city"], d["region"], d["country"]],
            channel="note",
        ):
            form.add_error(None, safety.message())
            return detail(r, pk, v, form)
        rule = ingredients.assess({"ingredients": details.get("items", [])})
        if rule >= ingredients.Rule.PRIVATE:
            form.add_error(
                None,
                ingredients.notice(rule)
                if rule == ingredients.Rule.REJECT
                else t("复现记录不能使用猫肉或狗肉。", "Recreations cannot use cat or dog meat."),
            )
        if form.errors:
            return detail(r, pk, v, form)
        if d["kind"] in ("success", "attempt") and f == b.family:
            return HttpResponse(
                t("只有其他家庭可以记录复现。", "Only another family can record a recreation."),
                status=400,
            )
        try:
            with transaction.atomic():
                if Note.objects.filter(
                    family=f,
                    page=p,
                    result=d["result"],
                    changes=d["changes"],
                    kind=d["kind"],
                    practice=details,
                ).exists():
                    messages.info(
                        r, t("这封信已收到，无需重复发送。", "This letter was already received.")
                    )
                    return redirect(p)
                if d["kind"] == "success" and not d["country"]:
                    d["country"], d["region"] = f.home_country, f.home_region
                note = Note.objects.create(
                    page=p,
                    family=f,
                    practice=details,
                    share_origin=bool(d["country"] and d["kind"] == "success"),
                    picture=save_photo(f, d["image"]) if d["image"] else None,
                    **{k: d[k] for k in ("kind", "changes", "result", "country", "region", "city")},
                )
                Confirmation.record(f, "letter", note)
                if note.picture_id:
                    Confirmation.record(f, "photo-public", note.picture)
                if community.gate(r, note):
                    note.hidden = True
                    note.save(update_fields=["hidden"])
                else:
                    return redirect(p.get_absolute_url() + f"#letter-{note.pk}")
        except PhotoError as exc:
            form.add_error("image", exc)
            return detail(r, pk, v, form)
    elif a == "remove":
        if not r.POST.get("id", "").isdecimal():
            raise Http404
        delete_letter(r, get(Note, page=p, family=f, pk=r.POST["id"]))
    else:
        raise Http404
    return redirect(p)


@require_POST
def report(r, pk):
    b = get(Book, pk=pk, public=True, hidden=False)
    page = b.pages.filter(approved=True).last()
    if not page:
        raise Http404
    return community.report(r, "page", page.pk)


def picture(r, pk, v, n=None, original=False):
    p = read(r, pk, v)
    if original:
        if p.book.family != me(r) or not p.photo:
            raise Http404
        return media.serve(r, p.portrait, download=True)
    if n is not None:
        if not (p.approved and p.book.public and not p.book.hidden):
            raise Http404
        return media.serve(r, get(letters(p), pk=n).picture, public=True)
    shared = public_cover(p)
    if "shared" in r.GET and not shared:
        raise Http404
    if not shared and p.book.family != me(r):
        raise Http404
    return media.serve(
        r,
        p.portrait,
        warm=p.warm,
        public=shared and p.approved and p.book.public and not p.book.hidden,
    )


def credit(r, p):
    return dict(
        family=p.book.family.name,
        cook=p.doc["cook"],
        version=p.number,
        url=r.build_absolute_uri(p.get_absolute_url()),
    )


def export(r, pk, v):
    p = read(r, pk, v)
    public = p.approved and p.book.public and not p.book.hidden
    data = dict(
        format="mama/1",
        recipe=places.projected(p.doc),
        version=p.number,
        source=credit(r, p),
        translations=[
            {"language": lang, "lines": values}
            for lang, values in p.translations.items()
            if translations.family_lines(p, lang)
        ],
        license="family-share/1" if public else "private",
        credits=p.credits,
        responses=[
            dict(
                family=n.family.name,
                **({"practice": n.practice} if n.practice else {}),
                **{k: getattr(n, k) for k in ("kind", "changes", "result", "city")},
                country=places.canonical(n.country, n.region)[0],
                region=places.canonical(n.country, n.region)[1],
            )
            for n in letters(p).exclude(family_id__in=community.ignored(me(r)))
        ]
        if public
        else [],
    )
    return JsonResponse(
        data,
        json_dumps_params={"ensure_ascii": False, "indent": 2},
        headers={"Content-Disposition": f'attachment; filename="mama-{pk}-v{v}.json"'},
    )


@login_required
@transaction.atomic
def languages(r, pk, v):
    page = get(Page, book__family=me(r), book_id=pk, number=v)
    return edit_languages(r, page)


@login_required
@transaction.atomic
def story_languages(r, pk):
    item = get(
        Memory.objects.select_for_update(),
        pk=pk,
        book__family=me(r),
        book__hidden=False,
        book__public=True,
        public=True,
        portrait__isnull=True,
    )
    if not item.text:
        raise Http404
    if r.method == "POST" and r.POST.get("revision") != str(item.revision):
        messages.error(
            r, t("这段记忆已更改，请重新核对。", "This memory has changed. Please check it again.")
        )
        return redirect(item)
    return edit_languages(r, item, story=True)


def edit_languages(r, page, *, story=False):
    # A story can have a different language from every version of its recipe.
    if not story:
        page.translations = translations.saved_bundle(page)
    source = [page.text] if story else translations.lines(page.doc)
    original = "" if story else translations.primary(page.doc["language"])
    raw = ""

    def editor():
        return render(
            r,
            "languages.html",
            dict(
                p=page,
                source=source,
                story=story,
                translation_languages=list(translation_languages()),
                origin=None if story else translations.origin(page.doc),
                raw=raw,
                original=original,
            ),
        )

    if r.method == "POST":
        if (
            community.cases(page)
            .filter(state__in=["held", "removed", "appealed", "denied", "reported", "escalated"])
            .exists()
        ):
            messages.error(
                r,
                t(
                    "这版正在复核或已下架，可申诉或提交修订版。",
                    "This version is under review or removed. Appeal or submit a revision.",
                ),
            )
            return redirect(page)
        raw = r.POST.get("bundle", "")
        try:
            remove = r.POST.get("remove")
            if remove == "1":
                updated = {}
            elif remove in page.translations:
                updated = {k: v for k, v in page.translations.items() if k != remove}
            elif not remove:
                updated = translations.validate_lines(
                    raw, source, original, page.translations, require_english=story
                )
            else:
                raise ValueError
            if not remove and safety.denied(updated, channel="translation"):
                messages.error(r, safety.message())
                return editor()
            if not story and not remove:
                rule = ingredients.assess(page.doc, updated)
                if rule == ingredients.Rule.REJECT or (
                    page.approved
                    and rule != ingredients.Rule.OK
                    and rule > ingredients.assess(page.doc, page.translations)
                ):
                    messages.error(
                        r,
                        ingredients.notice(rule)
                        if rule == ingredients.Rule.REJECT
                        else t(
                            "请核对译文中的实际食材。", "Check the ingredients in the translation."
                        ),
                    )
                    return editor()
            if not remove and (story or page.approved) and community.risk(updated):
                if safety.evaluate(updated)[0]:
                    messages.error(r, safety.message())
                    return editor()
                messages.error(
                    r,
                    t(
                        "译文中可能有联系方式，请移除后再保存。",
                        "Remove possible contact details before saving the translation.",
                    ),
                )
                return editor()
            page.translations = updated
            fields = ["translations"]
            if story:
                page.revision += 1
                fields.append("revision")
            if not remove:
                Confirmation.record(
                    page.book.family, "story-translation" if story else "recipe-translation", page
                )
            page.save(update_fields=fields)
            return redirect(page)
        except translations.MissingEnglish:
            messages.error(
                r,
                t(
                    "缺少英语。请让 AI 加上英文译文，再贴回完整回复。",
                    "Please ask your AI to include English and paste the full reply again.",
                ),
            )
        except (ValueError, RecursionError):
            messages.error(
                r,
                t(
                    "请让 AI 核对语言、行数和每行数字，再贴回完整回复。每版最多 12 种译文。",
                    "Ask your AI to check languages, line counts and numbers, then paste the full reply. Up to 12 translations per version.",
                ),
            )
    return editor()


@login_required
@require_http_methods(["GET"])
def celebrate(r, pk, v):
    p = get(
        Page.objects.select_related("book__family"),
        book_id=pk,
        number=v,
        book__family__manager=r.user,
    )
    if r.session.get("first_publication") != p.pk:
        return redirect(p)
    del r.session["first_publication"]
    if not p.approved or not p.book.public or p.book.hidden:
        return redirect(p)
    return render(r, "celebrate.html", dict(p=p, **celebration(p.doc)))
