"""A cook's own share page. The recorder chooses the relationship, never a model."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core import signing
from django.db import transaction
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404 as get
from django.shortcuts import redirect, render
from django.utils.translation import get_language
from django.views.decorators.http import require_http_methods, require_safe

from . import community
from .models import Page, Tribute
from .templatetags.words import country
from .templatetags.words import say as t

# First-person speech tags, including agreement in each locale.
RELATIONS = {
    "daughter": "我女儿说：|My daughter says: |Mi hija dice: |Mia figlia dice: |Ma fille dit : |娘が言うには、|Minha filha diz: |Meine Tochter sagt: |우리 딸이 말했어요. ",
    "son": "我儿子说：|My son says: |Mi hijo dice: |Mio figlio dice: |Mon fils dit : |息子が言うには、|Meu filho diz: |Mein Sohn sagt: |우리 아들이 말했어요. ",
    "granddaughter": "我孙女说：|My granddaughter says: |Mi nieta dice: |Mia nipote dice: |Ma petite-fille dit : |孫娘が言うには、|Minha neta diz: |Meine Enkelin sagt: |우리 손녀가 말했어요. ",
    "grandson": "我孙子说：|My grandson says: |Mi nieto dice: |Mio nipote dice: |Mon petit-fils dit : |孫息子が言うには、|Meu neto diz: |Mein Enkel sagt: |우리 손자가 말했어요. ",
    "neighbor": "我邻居说：|My neighbor says: |Mi vecino o vecina dice: |Chi abita accanto a me dice: |Mon voisin ou ma voisine dit : |お隣さんが言うには、|Quem mora ao lado diz: |Mein Nachbar oder meine Nachbarin sagt: |우리 이웃이 말했어요. ",
    "friend": "我朋友说：|My friend says: |Un amigo o una amiga dice: |Un amico o un’amica dice: |Un·e ami·e dit : |友人が言うには、|Um amigo ou uma amiga diz: |Ein Freund oder eine Freundin sagt: |내 친구가 말했어요. ",
    "custom": "我{}说：|My {} says: |Mi {} dice: |{} dice: |{} dit : |{}が言うには、|{} diz: |{} sagt: |{}의 말이에요. ",
}


# Maternal and paternal grandchildren have different everyday names in Chinese.
RELATIONS["maternal_girl"] = RELATIONS["granddaughter"].replace("我孙女说", "我外孙女说")
RELATIONS["maternal_boy"] = RELATIONS["grandson"].replace("我孙子说", "我外孙说")


def tag(key, custom=""):
    langs = ("zh", "en", "es", "it", "fr", "ja", "pt", "de", "ko")
    code = (get_language() or "en").split("-")[0]
    return RELATIONS[key].split("|")[langs.index(code) if code in langs else 1].format(custom)


def eligible(pk, v):
    return get(
        Page.objects.select_related("book__family"),
        book_id=pk,
        number=v,
        approved=True,
        book__public=True,
        book__hidden=False,
    )


def context(card):
    from .views import milestones

    page = card.page
    stats = milestones(page.book.family, page)
    places = list(filter(None, map(country, stats["places"])))
    prefix = tag(card.relation, card.custom)
    return dict(
        card=card,
        p=page,
        d=page.doc,
        photo=card.shared_photo,
        prefix=prefix,
        headline=prefix + page.doc["pride"],
        likes=stats["stars"],
        made=stats["success"],
        places=places,
    )


@require_safe
def show(request, pk, v):
    page = eligible(pk, v)
    card = get(Tribute.objects.select_related("photo"), page=page, enabled=True)
    card.page = page
    ctx = context(card)
    if request.GET.get("check"):
        photo = ctx["photo"]
        return JsonResponse(
            dict(
                headline=ctx["headline"],
                photo=photo.get_absolute_url() + "image/" if photo else "",
                likes=ctx["likes"],
                made=ctx["made"],
                places=ctx["places"],
            )
        )
    return render(request, "tribute.html", ctx)


@login_required
@require_http_methods(["GET", "POST"])
@transaction.atomic
def setup(request, pk, v):
    page = eligible(pk, v)
    if page.book.family.manager_id != request.user.pk:
        raise Http404
    existing = Tribute.objects.filter(page=page).first()
    previous = (
        [existing.enabled, existing.relation, existing.custom, existing.photo_id, existing.revision]
        if existing
        else None
    )
    available = page.book.memories.filter(public=True, portrait__isnull=False)
    chosen = request.POST.get("relation", existing.relation if existing else "")
    custom = request.POST.get("custom", existing.custom if existing else "").strip()
    selected = request.POST.get(
        "photo", str(existing.shared_photo.pk) if existing and existing.shared_photo else ""
    )
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "withdraw":
            if existing:
                community.close_submission(request, existing)
                existing.enabled = False
                existing.save(update_fields=["enabled"])
            return redirect(page)
        if action == "publish":
            try:
                uid, pid, key, label, mid, revision, before = signing.loads(
                    request.POST.get("token", ""), salt="tribute", max_age=1800
                )
            except (signing.BadSignature, ValueError):
                raise Http404
            if (uid, pid) != (request.user.pk, page.pk) or not request.POST.get("consent"):
                return HttpResponse(status=400)
            if before != previous:
                return HttpResponse(
                    t("分享内容已变化，请重新预览。", "Sharing changed. Preview again."), status=409
                )
            item = get(available, pk=mid, revision=revision) if mid else None
            if existing and existing.enabled and previous[1:] == [key, label, mid, revision]:
                return redirect(existing)
            if existing:
                community.close_submission(request, existing)
            card, _ = Tribute.objects.update_or_create(
                page=page,
                defaults=dict(
                    relation=key, custom=label, photo=item, revision=revision, enabled=False
                ),
            )
            if community.gate(request, card):
                return redirect("/community/")
            card.enabled = True
            card.save(update_fields=["enabled"])
            return redirect(card)
        if chosen not in RELATIONS or (
            chosen == "custom"
            and (not 0 < len(custom) <= 32 or community.risk(custom) or not custom.isprintable())
        ):
            messages.error(
                request,
                t(
                    "请选一个称呼，或写下不含联系方式的家人称呼。",
                    "Choose a relationship or enter a family name without contact details.",
                ),
            )
        else:
            if selected and (not selected.isdecimal() or len(selected) > 18):
                raise Http404
            item = get(available, pk=int(selected)) if selected else None
            label = custom if chosen == "custom" else ""
            revision = item.revision if item else 0
            card = Tribute(page=page, relation=chosen, custom=label, photo=item, revision=revision)
            token = signing.dumps(
                [
                    request.user.pk,
                    page.pk,
                    chosen,
                    label,
                    item.pk if item else None,
                    revision,
                    previous,
                ],
                salt="tribute",
            )
            return render(request, "tribute.html", dict(**context(card), token=token))
    return render(
        request,
        "tribute_setup.html",
        dict(
            p=page,
            chosen=chosen,
            custom=custom,
            selected=selected,
            existing=existing,
            photos=available,
            choices=[
                (k, tag(k).strip())
                for k in RELATIONS
                if k != "custom"
                and (
                    not k.startswith("maternal")
                    or (get_language() or "").startswith("zh")
                    or k == chosen
                )
            ],
        ),
    )
