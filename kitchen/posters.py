"""Project only currently public facts. No model or translation queue access."""

from django.http import JsonResponse
from django.utils.translation import override

from . import covers, places, relationships, translations, tribute
from .models import CoverTranslation, Tribute
from .templatetags.words import country, qr_link, say


def language(request, page):
    lang = request.GET.get("lang")
    if lang == "original":
        return translations.primary(page.doc["language"])
    return lang if lang in relationships.LANGS else relationships.language()


def info(request, page, card=None):
    from .views import milestones, public_cover

    doc = page.doc
    source = translations.primary(doc["language"])
    lang = language(request, page)
    path = card.get_absolute_url() if card else page.get_absolute_url() + "card/"
    suffix = ""
    if request.GET.get("lang") in (*relationships.LANGS, "original"):
        suffix = "?lang=" + request.GET["lang"]
        path += suffix
    selected = card or Tribute.objects.filter(page=page, enabled=True).first()
    raw = doc.get("relation") or doc["cook"]
    role = raw
    machine = False
    if source != lang:
        manual = selected.labels.get(lang, {}).get("forward") if selected else ""
        role = manual or relationships.label(raw, lang)
        if not role and doc.get("relation"):
            key = covers.role_key(page, lang)
            cached = CoverTranslation.objects.filter(pk=key).first() if key else None
            if cached and cached.ready:
                role = cached.ready["relation"]
                machine = True
        role = role or raw
    # Only a chosen relationship can add context. Avoid echoing common short forms.
    names = {raw.casefold(), role.casefold()}
    row = relationships.LOOKUP.get(raw.casefold())
    if row:
        names.update(k for k, v in relationships.LOOKUP.items() if v == row)
        names.add({"爸爸": "爸", "妈妈": "妈"}.get(row[0], ""))
    show_role = bool(
        not card
        and doc.get("relation")
        and not any(name and name in doc["pride"].casefold() for name in names)
    )
    highlights = doc.get("highlights", [])
    translated = False
    title = doc["title"]
    if source != lang:
        manual = dict(zip(translations.lines(doc), page.translations.get(lang, [])))
        if title in manual and all(line in manual for line in highlights):
            highlights = [manual[line] for line in highlights]
            title = manual.get(title, title)
        else:
            cached = CoverTranslation.objects.filter(pk=covers.identity(page, lang)).first()
            if cached and cached.ready and (not highlights or cached.ready.get("highlights")):
                highlights = cached.ready.get("highlights", [])
                title = cached.ready["title"]
                translated = True
    photo = ""
    portrait = None
    if card:
        item = card.shared_photo
        if item:
            photo = f"{item.get_absolute_url()}image/?shared=1&rev={item.revision}"
            portrait = item.portrait
    elif public_cover(page):
        photo = page.get_absolute_url() + "picture/?shared=1"
        portrait = page.portrait
    stats = milestones(page.book.family, page)
    with override("zh-hans" if lang == "zh" else lang):
        area = doc.get("region")
        if lang != source:
            area = places.region(doc.get("country"), area, lang) or area
        location = " · ".join(filter(None, [country(doc.get("country")), area]))
        likes = say("个家庭点赞", "family likes")
        made = say("次成功复现", "successful recreations")
        honors = "   ·   ".join(
            f"{n} {label}" for n, label in ((stats["stars"], likes), (stats["success"], made)) if n
        )
    return dict(
        path=path,
        suffix=suffix,
        lang=lang,
        source=source,
        photo=photo,
        mask=photo + "&mask=1" if portrait and "mask" in portrait.sizes else "",
        title=title,
        highlights=highlights,
        machine_highlights=translated,
        quote=doc["pride"],
        family=page.book.family.name,
        location=location,
        show_role=show_role,
        role=role,
        translated=machine,
        prefix=tribute.caption(card, lang) if card else "",
        honors=honors,
        kind="cook" if card else "recorder",
    )


def response(request, page, card=None):
    result = info(request, page, card)
    return JsonResponse(dict(content=result, qr=qr_link({"request": request}, result["path"])))
