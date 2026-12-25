"""Home only: a small weighted shuffle with room for overlooked kitchens."""

import random
from uuid import uuid4

from django.core.cache import caches
from django.core.paginator import Paginator
from django.db.models import Exists, F, OuterRef

from .models import Book, Memory

PAGE_SIZE = 18
FRONT = 4


def weight(doc, has_public_memory):
    # Approval is a prerequisite, not a proxy for professional credentials.
    # A family's own words ("unknown", "a handful") count as an answer.
    complete = all(doc.get(k) for k in ("ingredients", "steps", "cues", "conditions"))
    context = has_public_memory or any(
        doc.get(k) for k in ("unknown", "yield_text", "storage", "substitutes")
    )
    return 10 + 2 * int(complete) + int(context)


def shuffle(rows, rng):
    if hasattr(rows, "iterator"):
        rows = rows.iterator(chunk_size=8)
    # An exponential draw per dish gives weighted sampling without replacement.
    tickets = [
        (rng.expovariate(weight(doc, extra)), book, shows) for book, shows, doc, extra in rows
    ]
    tickets.sort()
    if len(tickets) > FRONT:
        lowest = min((n for _, _, n in tickets if n > 0), default=None)
        # With only one previously seen dish, it could otherwise monopolize
        # a slot even when every other recipe is new.
        if lowest == max(n for _, _, n in tickets):
            lowest = None
        # Keep the best random draw in each group. Randomize where it appears.
        reserved = []
        for count in (0, lowest):
            if count is None:
                continue
            index = next((i for i, (_, _, n) in enumerate(tickets) if n == count), None)
            if index is None:
                continue
            if index >= FRONT:
                slot = rng.choice([i for i in range(FRONT) if i not in reserved])
                tickets[index], tickets[slot] = tickets[slot], tickets[index]
                index = slot
            reserved.append(index)
    return [book for _, book, _ in tickets]


def candidates(books, rng):
    # Limit document parsing even on large shelves. Sample separate windows
    # to mix unrelated families, plus windows for new and overlooked books.
    ids = books.order_by("pk").values_list("pk", flat=True)
    ceiling = ids.last()
    if not ceiling:
        return set()
    small = list(ids[:199])
    if len(small) < 199:
        return set(small)
    sample = set()
    for _ in range(6):
        pivot = rng.randint(1, ceiling)
        batch = list(ids.filter(pk__gte=pivot)[:24])
        if len(batch) < 24:
            batch.extend(ids.filter(pk__lt=pivot)[: 24 - len(batch)])
        sample.update(batch)
    sample.update(ids.order_by("-pk")[:18])
    sample.update(ids.filter(front_shows__gt=0).order_by("front_shows", "pk")[:18])
    sample.update(ids.filter(front_shows=0)[:18])
    return sample


def draw(request, books, pages):
    cache = caches["discovery"]
    token = request.GET.get("draw", "")
    order = cache.get(token) if len(token) == 32 and token.isalnum() else None
    fresh = order is None
    if fresh:
        # Only IDs live in this short-lived pagination snapshot. Re-check all
        # publication, current version and photo permissions on every request.
        public_memory = Memory.objects.filter(book_id=OuterRef("book_id"), public=True)
        rng = random.SystemRandom()
        rows = (
            pages(candidates(books, rng))
            .order_by()
            .values_list("book_id", "book__front_shows", "doc", Exists(public_memory))
        )
        order = shuffle(rows, rng)
        token = ""
        if len(order) > PAGE_SIZE:
            token = uuid4().hex
            cache.set(token, order, timeout=1800)
    cards = Paginator(order, PAGE_SIZE).get_page(request.GET.get("page"))
    current = {p.book_id: p for p in pages(cards.object_list)}
    cards.object_list = [current[k] for k in cards.object_list if k in current]
    if fresh and cards.number == 1 and request.method == "GET" and cards:
        Book.objects.filter(
            pk__in=[p.book_id for p in cards[:FRONT]], public=True, hidden=False
        ).update(front_shows=F("front_shows") + 1)
    return cards, token
