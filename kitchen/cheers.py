"""One transient thank-you for a new like. No location service or model calls."""

import json
from math import asin, cos, radians, sin, sqrt
from pathlib import Path

from django.http import JsonResponse
from django.shortcuts import redirect
from django.template.loader import render_to_string

from . import places, relationships
from .templatetags.words import say as t

# Rounded Google DSPL reference points, CC BY 4.0. See docs/provenance.md.
POINTS = json.loads(Path(__file__).with_name("place_points.json").read_text())


def distance(origin, roots):
    if origin not in POINTS or roots not in POINTS or origin == roots:
        return None
    lat1, lon1 = map(radians, POINTS[origin])
    lat2, lon2 = map(radians, POINTS[roots])
    h = sin((lat1 - lat2) / 2) ** 2 + cos(lat1) * cos(lat2) * sin((lon1 - lon2) / 2) ** 2
    km = 2 * 6371 * asin(sqrt(min(1, h)))
    # Never imply street-level accuracy or display a rounded zero.
    return round(km / 100) * 100 if km >= 100 else None


def thanks(doc, origin):
    roots = places.canonical(doc.get("country", ""), "")[0]
    km = distance(origin, roots)
    title = t("谢谢你的喜欢！", "Thanks for the love!")
    if km:
        lang = relationships.language()
        sep = {"es": ".", "de": ".", "it": ".", "pt": ".", "fr": " "}.get(lang, ",")
        title = t("你的喜欢跨越了约{}公里！", "Your like traveled about {} km!").format(
            f"{km:,}".replace(",", sep)
        )
    role = relationships.label(doc.get("relation") or doc.get("cook"), "zh")
    if relationships.language() == "zh" and role and len(role) <= 4:
        detail = (
            f"{role}要是知道了，说不定会多吃一碗饭！" if km else f"又有一个人喜欢{role}的手艺啦！"
        )
    else:
        detail = t("这份手艺，又多了一个人喜欢！", "One more fan of this family’s cooking!")
    return dict(title=title, detail=detail)


def respond(request, page, family, *, created=False):
    if request.headers.get("X-Album-Reaction") != "1":
        return redirect(page.get_absolute_url() + "#star")
    from .models import SupportOrigin
    from .views import milestones

    book = page.book
    liked = book.stars.filter(pk=family.pk).exists()
    origin = (
        SupportOrigin.objects.filter(book=book, family=family)
        .values_list("country", flat=True)
        .first()
        if liked
        else None
    )
    stats = milestones(book.family, page)
    context = dict(
        p=page, starred=liked, support_place=origin, support_choices=places.choices, **stats
    )
    return JsonResponse(
        dict(
            liked=liked,
            stars=stats["stars"],
            feedback=thanks(page.doc, origin) if created and liked else None,
            support=render_to_string("support_choice.html", context, request=request),
            honors=render_to_string("honors.html", context, request=request),
        ),
        headers={"Cache-Control": "private, no-store"},
    )
