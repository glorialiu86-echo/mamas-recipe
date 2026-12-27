"""Project only currently public facts. No model or translation queue access."""

from django.http import JsonResponse
from django.utils.translation import override

from . import covers, places, relationships, translations, tribute
from .models import CoverTranslation, Tribute
from .templatetags.words import honor_count, qr_link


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
    stats = milestones(page.book.family, page)
    if card:
        item = card.shared_photo
        photo = f"{item.get_absolute_url()}image/?shared=1&rev={item.revision}" if item else ""
        portrait = item.portrait if item else None
        return dict(
            kind="cook",
            path=path,
            suffix=suffix,
            lang=lang,
            source=source,
            qr_path=page.book.family.get_absolute_url(),
            photo=photo,
            mask=photo + "&mask=1" if portrait and "mask" in portrait.sizes else "",
            prefix=tribute.caption(card, lang),
            quote=doc["pride"],
            invite=tribute.invitation(lang),
            reach=places.reach(stats["places"], lang),
            awards=tribute.awards(stats, lang),
        )
    selected = Tribute.objects.filter(page=page, enabled=True).first()
    raw = doc.get("relation") or doc["cook"]
    role = raw
    machine = False
    if source != lang:
        manual = selected.labels.get(lang, {}).get("forward") if selected else ""
        role = manual or relationships.label(raw, lang)
        if not role and doc.get("relation"):
            key = covers.role_key(page, lang)
            cached = CoverTranslation.objects.filter(pk=key).first() if key else None
            if cached and covers.usable(page, cached.ready):
                role = cached.ready["relation"]
                machine = True
        role = role or raw
    # Only a chosen relationship can add context. Avoid echoing common short forms.
    names = {raw.casefold(), role.casefold()}
    row = relationships.LOOKUP.get(raw.casefold())
    if row:
        names.update(k for k, v in relationships.LOOKUP.items() if v == row)
        names.add({"爸爸": "爸", "妈妈": "妈"}.get(row[0], ""))
    highlights = doc.get("highlights", [])
    translated = False
    fallback = False
    title = doc["title"]
    if source != lang:
        manual = translations.family_lines(page, lang)
        if title in manual and all(line in manual for line in highlights):
            highlights = [manual[line] for line in highlights]
            title = manual.get(title, title)
        else:
            cached = CoverTranslation.objects.filter(pk=covers.identity(page, lang)).first()
            if (
                cached
                and covers.usable(page, cached.ready)
                and (not highlights or cached.ready.get("highlights"))
            ):
                highlights = cached.ready.get("highlights", [])
                title = cached.ready["title"]
                translated = True
            else:
                fallback = True
    show_role = bool(
        doc.get("relation")
        and not any(
            name and (name in doc["pride"].casefold() or name in title.casefold())
            for name in names
        )
    )
    photo = ""
    portrait = None
    if public_cover(page):
        photo = page.get_absolute_url() + "picture/?shared=1"
        portrait = page.portrait
    with override("zh-hans" if lang == "zh" else lang):
        location = places.location(doc.get("country"), doc.get("region"), lang)
        honors = "   ·   ".join(
            filter(
                None, (honor_count("like", stats["stars"]), honor_count("made", stats["success"]))
            )
        )
    return dict(
        path=path,
        qr_path=path,
        suffix=suffix,
        lang=lang,
        source=source,
        photo=photo,
        mask=photo + "&mask=1" if portrait and "mask" in portrait.sizes else "",
        title=title,
        highlights=highlights,
        machine_highlights=translated,
        fallback=fallback,
        quote=doc["pride"],
        family=page.book.family.name,
        location=location,
        show_role=show_role,
        role=role,
        translated=machine,
        prefix="",
        honors=honors,
        kind="recorder",
    )


def response(request, page, card=None):
    result = info(request, page, card)
    return JsonResponse(dict(content=result, qr=qr_link({"request": request}, result["qr_path"])))
