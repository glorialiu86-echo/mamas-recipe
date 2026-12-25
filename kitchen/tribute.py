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

from . import community, places, relationships, safety, translations
from .models import Confirmation, Page, Tribute
from .templatetags.words import say as t

# First-person speech tags, including agreement in each locale.
RELATIONS = {
    "daughter": "我女儿说：|My daughter says: |Mi hija dice: |Mia figlia dice: |Ma fille dit : |娘が言うには、|Minha filha diz: |Meine Tochter sagt: |우리 딸이 말했어요. ",
    "son": "我儿子说：|My son says: |Mi hijo dice: |Mio figlio dice: |Mon fils dit : |息子が言うには、|Meu filho diz: |Mein Sohn sagt: |우리 아들이 말했어요. ",
    "granddaughter": "我孙女说：|My granddaughter says: |Mi nieta dice: |Mia nipote dice: |Ma petite-fille dit : |孫娘が言うには、|Minha neta diz: |Meine Enkelin sagt: |우리 손녀가 말했어요. ",
    "grandson": "我孙子说：|My grandson says: |Mi nieto dice: |Mio nipote dice: |Mon petit-fils dit : |孫息子が言うには、|Meu neto diz: |Mein Enkel sagt: |우리 손자가 말했어요. ",
    "neighbor": "我邻居说：|My neighbor says: |Mi vecino o vecina dice: |Chi abita accanto a me dice: |Mon voisin ou ma voisine dit : |お隣さんが言うには、|Quem mora ao lado diz: |Mein Nachbar oder meine Nachbarin sagt: |우리 이웃이 말했어요. ",
    "friend": "我朋友说：|My friend says: |Un amigo o una amiga dice: |Un amico o un’amica dice: |Un·e ami·e dit : |友人が言うには、|Um amigo ou uma amiga diz: |Ein Freund oder eine Freundin sagt: |내 친구가 말했어요. ",
    "student": "我的学生说：|My student says: |Mi estudiante dice: |Un mio studente dice: |Mon élève dit : |教え子が言うには、|Meu estudante diz: |Mein Schüler sagt: |내 제자가 말했어요. ",
    "raised": "我带大的孩子说：|The child I raised says: |La persona que crié dice: |Chi ho cresciuto dice: |La personne que j’ai élevée dit : |私が育てた子が言うには、|Quem eu criei diz: |Das Kind, das ich großgezogen habe, sagt: |내가 키운 아이가 말했어요. ",
    "godchild": "我的干孩子说：|My godchild says: |Mi ahijado o ahijada dice: |Il mio figlioccio o la mia figlioccia dice: |Mon filleul ou ma filleule dit : |私の代子が言うには、|Meu afilhado ou minha afilhada diz: |Mein Patenkind sagt: |내 대자녀가 말했어요. ",
    "partner": "我爱人说：|My partner says: |Mi pareja dice: |La mia dolce metà dice: |Mon ou ma partenaire dit : |パートナーが言うには、|Meu amor diz: |Mein Lieblingsmensch sagt: |내 파트너가 말했어요. ",
    "custom": "我{}说：|My {} says: |Mi {} dice: |{} dice: |{} dit : |{}が言うには、|{} diz: |{} sagt: |{}의 말이에요. ",
}


# Maternal and paternal grandchildren have different everyday names in Chinese.
RELATIONS["maternal_girl"] = RELATIONS["granddaughter"].replace("我孙女说", "我外孙女说")
RELATIONS["maternal_boy"] = RELATIONS["grandson"].replace("我孙子说", "我外孙说")


def tag(key, custom="", lang=None):
    langs = ("zh", "en", "es", "it", "fr", "ja", "pt", "de", "ko")
    code = lang or relationships.language()
    frame = RELATIONS[key].split("|")[langs.index(code) if code in langs else 1]
    if key == "custom" and code == "zh" and custom.startswith("我"):
        frame = "{}说："
    if key == "custom" and code == "en" and custom.casefold().startswith(("my ", "the ")):
        frame = "{} says: "
    return frame.format(custom)


def eligible(pk, v):
    return get(
        Page.objects.select_related("book__family"),
        book_id=pk,
        number=v,
        approved=True,
        book__public=True,
        book__hidden=False,
    )


def caption(card, code):
    if card.relation == "custom" and code == translations.primary(card.page.doc["language"]):
        return tag("custom", card.custom, code)
    custom = (
        card.labels.get(code, {}).get("reverse")
        or relationships.label(card.custom, code)
        or card.custom
    )
    return tag(card.relation, custom, code)


# Strip only the known local speech suffix. The user's custom name stays intact.
INVITES = {
    "zh": ("说：", "快来看看{}给我建的全球后援会！"),
    "en": (" says: ", "Come see the global fan club {} started for me!"),
    "es": (" dice: ", "¡Mira el club mundial de fans que me creó {}!"),
    "it": (" dice: ", "Guarda il fan club mondiale che mi ha creato {}!"),
    "fr": (" dit : ", "Découvre le fan-club mondial que {} a créé pour moi !"),
    "ja": ("が言うには、", "{}が作ってくれた世界のファンクラブを見に来てね！"),
    "pt": (" diz: ", "Venha ver o fã-clube mundial que {} criou para mim!"),
    "de": (" sagt: ", "Schau, {} hat mir einen weltweiten Fanclub gegründet!"),
    "ko": (" 말했어요. ", "{} 만들어 준 제 글로벌 팬클럽을 구경해 보세요!"),
}


def invitation(card, code):
    suffix, frame = INVITES.get(code, INVITES["en"])
    name = caption(card, code).removesuffix(suffix)
    if code == "ko" and card.relation == "custom":
        name += (
            "이" if 0xAC00 <= ord(name[-1]) <= 0xD7A3 and (ord(name[-1]) - 0xAC00) % 28 else "가"
        )
    if code in ("en", "es", "it", "fr", "pt", "de") and card.relation != "custom":
        name = name[:1].lower() + name[1:]
    return frame.format(name)


# Count companions belong on the number baseline. A second phrase completes
# the thought. Inflect the noun and verb together where the language needs it.
AWARDS = {
    "zh": (("个", "家庭为我点赞"), ("次", "在别家成功复现")),
    "en": (("family|families", "liked my dish"), ("time|times", "others made it")),
    "es": (
        ("familia|familias", "me dio un me gusta|me dieron un me gusta"),
        ("vez|veces", "hicieron mi plato"),
    ),
    "it": (
        ("famiglia|famiglie", "mi ha dato un like|mi hanno dato un like"),
        ("volta|volte", "hanno rifatto il piatto"),
    ),
    "fr": (
        ("famille|familles", "a aimé mon plat|ont aimé mon plat"),
        ("fois", "mon plat a été refait"),
    ),
    "ja": (("組", "家族からのいいね！"), ("回", "ほかの家で再現！")),
    "pt": (
        ("família|famílias", "curtiu meu prato|curtiram meu prato"),
        ("vez|vezes", "refizeram meu prato"),
    ),
    "de": (("Familie|Familien", "mag mein Gericht|mögen mein Gericht"), ("Mal", "nachgekocht")),
    "ko": (("가구", "좋아요를 눌렀어요"), ("번", "따라 만들어 봤어요")),
}


def awards(stats, lang):
    result = []
    for n, (unit, line) in zip((stats["stars"], stats["success"]), AWARDS.get(lang, AWARDS["en"])):
        if n:
            index = 0 if n == 1 else -1
            result.append(dict(count=n, unit=unit.split("|")[index], label=line.split("|")[index]))
    return result


def context(card, code=None):
    from .views import milestones

    page = card.page
    stats = milestones(page.book.family, page)
    coverage = places.reach(stats["places"], code or relationships.language())
    prefix = caption(card, code or relationships.language())
    return dict(
        card=card,
        p=page,
        d=page.doc,
        photo=card.shared_photo,
        prefix=prefix,
        headline=prefix + page.doc["pride"],
        invite=invitation(card, code or relationships.language()),
        awards=awards(stats, code or relationships.language()),
        likes=stats["stars"],
        made=stats["success"],
        places=coverage["names"] if coverage else [],
        reach=coverage,
    )


@require_safe
def show(request, pk, v):
    page = eligible(pk, v)
    card = get(Tribute.objects.select_related("photo"), page=page, enabled=True)
    card.page = page
    from . import posters

    if request.GET.get("art"):
        return posters.response(request, page, card)
    ctx = context(card, posters.language(request, page))
    ctx["poster_info"] = posters.info(request, page, card)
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
        [
            existing.enabled,
            existing.relation,
            existing.custom,
            existing.photo_id,
            existing.revision,
            existing.labels,
        ]
        if existing
        else None
    )
    available = page.book.memories.filter(public=True, portrait__isnull=False)
    chosen = request.POST.get("relation", existing.relation if existing else "")
    custom = request.POST.get("custom", existing.custom if existing else "").strip()
    labels = existing.labels.copy() if existing else {}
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
                uid, pid, key, label, mid, revision, before, labels = signing.loads(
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
            if community.risk([label, labels]):
                return HttpResponse(safety.message(), status=400)
            item = get(available, pk=mid, revision=revision) if mid else None
            if (
                existing
                and existing.enabled
                and previous[1:] == [key, label, mid, revision, labels]
            ):
                return redirect(existing)
            if existing:
                community.close_submission(request, existing)
            Confirmation.record(page.book.family, "tribute", page)
            if item:
                Confirmation.record(page.book.family, "photo-poster", item.portrait)
            card, _ = Tribute.objects.update_or_create(
                page=page,
                defaults=dict(
                    relation=key,
                    custom=label,
                    photo=item,
                    revision=revision,
                    enabled=False,
                    labels=labels,
                ),
            )
            if community.gate(request, card):
                return redirect("/community/")
            card.enabled = True
            card.save(update_fields=["enabled"])
            return redirect(card)
        labels = {}
        for code in relationships.LANGS:
            pair = {}
            for side in ("forward", "reverse"):
                word = request.POST.get(f"{side}_{code}", "").strip()
                if (
                    code == translations.primary(page.doc["language"])
                    or not word
                    or (side == "reverse" and chosen != "custom")
                    or (side == "forward" and not page.doc.get("relation"))
                ):
                    continue
                if len(word) > 50 or not word.isprintable() or community.risk(word):
                    return HttpResponse(
                        t("请核对称呼译文。", "Check the translated names."), status=400
                    )
                pair[side] = word
            if pair:
                labels[code] = pair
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
            card = Tribute(
                page=page,
                relation=chosen,
                custom=label,
                photo=item,
                revision=revision,
                labels=labels,
            )
            token = signing.dumps(
                [
                    request.user.pk,
                    page.pk,
                    chosen,
                    label,
                    item.pk if item else None,
                    revision,
                    previous,
                    labels,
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
            label_rows=[
                (code, labels.get(code, {}))
                for code in relationships.LANGS
                if code != translations.primary(page.doc["language"])
            ],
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
