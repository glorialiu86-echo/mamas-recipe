"""Public search discovery uses the same current editions as the catalogue."""

from xml.etree import ElementTree as ET

from django.http import HttpResponse
from django.urls import reverse
from django.views.decorators.http import require_safe

from .catalog import current_pages
from .memories import public_items
from .models import Book, Memory, Page


def indexable(request, response):
    if (
        request.method not in ("GET", "HEAD")
        or response.status_code != 200
        or request.GET
        or request.user.is_authenticated
        or not request.resolver_match
    ):
        return False
    match = request.resolver_match
    if match.url_name in ("home", "about"):
        return True
    if match.url_name != "page":
        return False
    pk, version = match.kwargs["pk"], match.kwargs["v"]
    return (
        request.path == reverse("page", args=[pk, version])
        and current_pages(Page.objects.filter(book_id=pk, number=version)).exists()
    )


def training_paths():
    # robots.txt is public, even when read by a signed-in manager. Never list drafts.
    excluded = Book.objects.filter(
        public=True, hidden=False, pages__approved=True, family__allow_ai_training=False
    )
    paths = set()
    for book, family in excluded.values_list("pk", "family_id").distinct():
        paths.update((f"/r/{book}/", f"/family/{family}/"))
    if paths:
        # A single feed can contain cards from several households.
        paths.update(("/$", "/?", "/search/", "/cards/translation/"))
        items = Memory.objects.filter(public_items(), book__in=excluded)
        paths.update(f"/memory/{pk}/" for pk in items.values_list("pk", flat=True))

        # Django's int converter also accepts non-canonical zero-padded IDs.
        paths.update(("/r/0", "/family/0", "/memory/0"))
    return paths


@require_safe
def robots(request):
    sitemap_url = request.build_absolute_uri(reverse("sitemap"))
    paths = training_paths()
    rules = ""
    if paths:
        exclusions = "".join(f"Disallow: {path}\n" for path in sorted(paths))
        # Stay within the 500 KiB parser limit without truncating opt-outs.
        if len(exclusions) > 500 * 1024 - 512:
            exclusions = "Disallow: /\n"
        rules = (
            "User-agent: GPTBot\nUser-agent: Google-Extended\nUser-agent: ClaudeBot\n"
            + exclusions
            + "\n"
        )
    return HttpResponse(
        f"{rules}User-agent: *\nAllow: /\n\nSitemap: {sitemap_url}\n",
        content_type="text/plain; charset=utf-8",
    )


@require_safe
def sitemap(request):
    root = ET.Element("urlset", xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")

    def add(path):
        ET.SubElement(ET.SubElement(root, "url"), "loc").text = request.build_absolute_uri(path)

    add(reverse("home"))
    add(reverse("about"))
    for page in (
        current_pages(Page.objects.only("book_id", "number")).order_by("book_id").iterator()
    ):
        add(page.get_absolute_url())
    return HttpResponse(
        ET.tostring(root, encoding="utf-8", xml_declaration=True), content_type="application/xml"
    )
