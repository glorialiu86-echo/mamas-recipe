"""Small multilingual public catalog. Match fields on one and the same public revision."""

import random
import re
from functools import lru_cache

from django.core.paginator import Paginator
from django.db.models import F, Q
from django.db.models.expressions import RawSQL
from django.shortcuts import redirect, render
from django.views.decorators.http import require_safe

from . import alignments, catalog, community, covers, places
from . import vocabulary as vocab
from .models import Book, Page, SearchTag
from .templatetags.words import say as t

FIELDS = ("q", "title", "ingredient", "festival", "country", "region", "family", "relation", "cook")
MAX_TERMS = 12
GROUPS = {
    "title": vocab.DISHES + vocab.FOODS,
    "ingredient": vocab.FOODS,
    "region": vocab.REGIONS,
    "festival": vocab.FESTIVALS,
    "relation": vocab.RELATIONS,
}


@lru_cache(maxsize=1)
def aliases():
    result = {}
    for kind, groups in GROUPS.items():
        for group in groups:
            for word in group:
                result.setdefault(word, {})[kind] = group
    for broad, specific in vocab.FOOD_TYPES.items():
        group = result[broad]["ingredient"]
        extra = tuple(
            alias for name in specific for alias in result.get(name, {}).get("ingredient", (name,))
        )
        for word in group:
            result[word]["ingredient"] = group + extra
    for code, names in vocab.country_names().items():
        for name in names:
            result.setdefault(name, {}).setdefault("country", set()).add(code.lower())
    return result


def parts(kind, text):
    # A phrase such as "new york" or "spring onion" is one concept.
    for value in vocab.split_tags(text):
        if kind in ("region", "q") and places.resolve("CN", value):
            yield vocab.normalize(value)
            continue
        words = vocab.normalize(value).split()
        while words:
            length = 1
            for n in range(min(len(words), 6), 1, -1):
                entry = aliases().get(" ".join(words[:n]))
                if entry and (kind == "q" or kind in entry):
                    length = n
                    break
            yield " ".join(words[:length])
            del words[:length]


def filter_terms(values):
    # Resolve the whole selection before punctuation or spaces split a place name.
    for kind, text in values.items():
        if not text:
            continue
        if kind in ("country", "region"):
            name = vocab.normalize(text)
            if kind == "country" and "country" in aliases().get(name, {}):
                yield kind, name
                continue
            # The catalog already indexes every localized variant. Exact equality
            # keeps namesakes across countries without matching a longer name.
            if kind == "region" and any(name in places.subdivisions(c) for c in places.COUNTRIES):
                yield "exact_region", name
                continue
        for word in parts(kind, text):
            yield kind, word


def contains(words, *, whole=False):
    # Parameterized, quoted phrases only. User input is normalized before
    # building FTS syntax and cannot supply operators or field names.
    def phrase(word):
        text = catalog.tokens(word)
        if whole and re.fullmatch("[a-z ]+", word):
            text = "gap " + text + " gap"
        return '"' + text + '"'

    query = " OR ".join(phrase(w) for w in sorted(set(words)) if w)
    return Q(pk__in=RawSQL("SELECT rowid FROM kitchen_fts WHERE kitchen_fts MATCH %s", (query,)))


def kinds(kind):
    return ("relation", "role_alias") if kind == "relation" else (kind,)


def match(kind, word):
    if kind == "exact_region":
        return Q(kind="region", value=word)
    lookup = aliases().get(word, {})
    where = Q(pk__in=[])
    if kind != "country":
        literal = contains([word])
        where |= (
            (literal & ~Q(kind="country")) if kind == "q" else (literal & Q(kind__in=kinds(kind)))
        )
    for field, group in lookup.items():
        if kind not in ("q", field):
            continue
        if field == "country":
            where |= Q(kind="country", value__in=group)
        elif field == "relation":
            where |= Q(kind__in=kinds(field), value__in=group)
        else:
            where |= Q(kind=field) & contains(group, whole=True)
    if kind == "country" and "country" not in lookup:
        codes = [
            code.lower()
            for code, names in vocab.country_names().items()
            if any(word in name for name in names)
        ]
        where |= Q(kind="country", value__in=codes)
    return where


def close(a, b):
    """One insertion, deletion, substitution or transposition."""
    if abs(len(a) - len(b)) > 1:
        return False
    if len(a) > len(b):
        a, b = b, a
    for i, c in enumerate(a):
        if c != b[i]:
            if len(a) < len(b):
                return a[i:] == b[i + 1 :]
            return a[i + 1 :] == b[i + 1 :] or (
                a[i : i + 2] == b[i : i + 2][::-1] and a[i + 2 :] == b[i + 2 :]
            )
    return True


def typo_candidate(word):
    return 4 <= len(word) <= 45 or (len(word) == 3 and re.fullmatch(r"[一-鿿]{3}", word))


def compounds(terms):
    """Try adjacent known concepts such as 春节番茄鸡蛋 only after a literal miss."""
    for kind, word in terms:
        if kind not in ("q", "ingredient") or not re.fullmatch(r"[一-鿿]{4,24}", word):
            yield kind, word
            continue
        remaining = word
        pieces = []
        while remaining:
            for n in range(min(8, len(remaining)), 1, -1):
                entry = aliases().get(remaining[:n])
                if entry and (kind == "q" or kind in entry):
                    pieces.append(remaining[:n])
                    remaining = remaining[n:]
                    break
            else:
                break
        if not remaining and len(pieces) > 1:
            yield from ((kind, part) for part in pieces)
        else:
            yield kind, word


def alternatives(kind, word, visible):
    # An empty result must not silently move a family across borders.
    if kind == "exact_region" or (kind in ("country", "q") and "country" in aliases().get(word, {})):
        return set()
    if kind in ("region", "q") and places.resolve("CN", word):
        return set()
    if not typo_candidate(word):
        return set()
    options = {
        s for s, fields in aliases().items() if (kind == "q" or kind in fields) and close(s, word)
    }
    if kind != "country":
        # One transposition can touch two adjacent segments. At least one
        # of the three survives, so shortlist via FTS before comparing.
        n = len(word) // 3
        segments = [word[:n], word[n : 2 * n], word[2 * n :]]
        candidates = SearchTag.objects.filter(contains(segments), page__in=visible)
        if kind != "q":
            candidates = candidates.filter(kind__in=kinds(kind))
        for value in candidates.values_list("value", flat=True).distinct()[:800]:
            options.update(w for w in value.split() if close(w, word))
    return sorted(options - {word})[:6]


def results(pages, terms, fuzzy=False):
    selected = pages
    for kind, word in terms:
        predicate = match(kind, word)
        if fuzzy:
            for alternate in alternatives(kind, word, pages):
                predicate |= match(kind, alternate)
        tags = SearchTag.objects.filter(predicate)
        selected = selected.filter(pk__in=tags.values("page_id"))
    return selected


@require_safe
def explore(r):
    from .views import me

    values = {k: r.GET.get(k, "").strip() for k in FIELDS}
    advanced = any(values[k] for k in FIELDS if k != "q")

    def retry(message):
        return render(
            r,
            "search.html",
            dict(
                filters=values,
                advanced=advanced,
                query=True,
                countries=places.choices(),
                problem=message,
            ),
            status=400,
        )

    if any(len(v) > 100 for v in values.values()) or sum(map(len, values.values())) > 280:
        return retry(t("关键词太长了，请缩短后再搜。", "Shorten your search."))
    terms = list(dict.fromkeys(filter_terms(values)))
    if len(terms) > MAX_TERMS:
        return retry(t("关键词太多了，请减少几个再搜。", "Try fewer keywords."))
    pages = catalog.current_pages(Page.objects.all()).exclude(
        book__family_id__in=community.ignored(me(r))
    )
    role = r.GET.get("parent", "")
    side = r.GET.get("alignment", "")
    if role or side:
        if role not in alignments.PARENTS or side not in Book.Alignment.values:
            return retry(t("这个专题暂不可用，试试搜菜名。", "This topic is unavailable. Try a dish name."))
        pages = pages.filter(
            book__alignment=side,
            search_tags__kind="relation",
            search_tags__value__in=alignments.PARENTS[role],
        )
    matches = results(pages, terms)
    fuzzy = False
    if any(values.values()) and not terms:
        matches = pages.none()
    if terms and not matches.exists():
        split = list(compounds(terms))
        if split != terms and len(split) <= MAX_TERMS:
            matches = results(pages, split)
        if any(typo_candidate(w) for _, w in terms) and (split == terms or not matches.exists()):
            matches = results(pages, terms, True)
            fuzzy = True
    matches = (
        matches.select_related("book__family", "portrait")
        .annotate(shared_cover=F("portrait__memory__public"))
        .order_by("-pk")
    )
    paginator = Paginator(matches, 18)
    if r.GET.get("random") and paginator.count:
        offset = random.randrange(paginator.count)
        chosen = matches[offset : offset + 1].first()
        if chosen:
            return redirect(chosen)
    cards = paginator.get_page(r.GET.get("page"))
    covers.prepare(cards, r)
    query = r.GET.copy()
    for key in list(query):
        if key not in FIELDS or not values[key]:
            del query[key]
    if role:
        query.update(parent=role, alignment=side)
    return render(
        r,
        "search.html",
        dict(
            cards=cards,
            featured=alignments.featured(role or alignments.season()),
            topic=alignments.topic(role, side) if role else "",
            countries=places.choices(),
            filters=values,
            advanced=advanced,
            query=query.urlencode(),
            fuzzy=fuzzy and bool(cards),
        ),
    )
