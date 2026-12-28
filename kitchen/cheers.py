"""One transient thank-you for a new like. No location service or model calls."""

import json
from math import asin, cos, radians, sin, sqrt
from pathlib import Path

from django.http import JsonResponse
from django.shortcuts import redirect
from django.template.loader import render_to_string

from . import places, relationships
from .templatetags.words import display_count, honor_count
from .templatetags.words import say as t

# Rounded Google DSPL reference points, CC BY 4.0. See docs/provenance.md.
POINTS = json.loads(Path(__file__).with_name("place_points.json").read_text())


REGIONS = json.loads(Path(__file__).with_name("region_points.json").read_text())


def distance(origin, roots, origin_region="", roots_region=""):
    if origin not in places.COUNTRIES or roots not in places.COUNTRIES:
        return None
    if origin == roots:
        source = places.resolve(origin, origin_region)
        destination = places.resolve(roots, roots_region)
        return estimate(REGIONS, source, destination, 10)
    return estimate(POINTS, origin, roots, 100)


def estimate(points, origin, roots, precision):
    if origin not in points or roots not in points or origin == roots:
        return None
    lat1, lon1 = map(radians, points[origin])
    lat2, lon2 = map(radians, points[roots])
    h = sin((lat1 - lat2) / 2) ** 2 + cos(lat1) * cos(lat2) * sin((lon1 - lon2) / 2) ** 2
    km = 2 * 6371 * asin(sqrt(min(1, h)))
    # Never imply street-level accuracy or display a rounded zero.
    return round(km / precision) * precision if km >= precision else None


def thanks(doc, origin, origin_region="", family=None):
    roots, area = places.canonical(doc.get("country", ""), doc.get("region", ""))
    if family:
        roots, area = family.home_country, family.home_region
    km = distance(origin, roots, origin_region, area)
    lang = relationships.language()
    if km:
        sep = {"es": ".", "de": ".", "it": ".", "pt": ".", "fr": " "}.get(lang, ",")
        number = f"{km:,}".replace(",", sep)
        title = t("你的喜欢跨越了约{}公里！", "Your like traveled about {} km!").format(number)
        return dict(title=title, number=number)
    role = relationships.label(doc.get("relation") or doc.get("cook"), "zh")
    if lang == "zh" and role and len(role) <= 4:
        title = f"{role}说不定会高兴得多吃一碗饭！"
    else:
        title = t("这一赞，说不定能让大厨多吃一碗饭！", "The cook might just go for seconds!")
    return dict(title=title, number="", punch="多吃一碗饭！" if lang == "zh" else "")


def respond(request, page, family, *, created=False):
    if request.headers.get("X-Album-Reaction") != "1":
        return redirect(page.get_absolute_url() + "#star")
    from .views import milestones

    book = page.book
    liked = book.stars.filter(pk=family.pk).exists()
    stats = milestones(book.family, page)
    context = dict(p=page, **stats)
    return JsonResponse(
        dict(
            liked=liked,
            stars=stats["stars"],
            display_stars=display_count(stats["stars"]),
            star_label=honor_count("star", stats["stars"]),
            feedback=thanks(page.doc, family.home_country, family.home_region, book.family)
            if created and liked
            else None,
            honors=render_to_string("honors.html", context, request=request),
        ),
        headers={"Cache-Control": "private, no-store"},
    )
