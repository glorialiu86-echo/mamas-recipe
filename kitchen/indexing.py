"""Public search discovery uses the same current editions as the catalogue."""

from xml.etree import ElementTree as ET

from django.http import HttpResponse
from django.urls import reverse
from django.views.decorators.http import require_safe

from .catalog import current_pages
from .models import Page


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


@require_safe
def robots(request):
    sitemap_url = request.build_absolute_uri(reverse("sitemap"))
    return HttpResponse(
        "User-agent: GPTBot\nUser-agent: Google-Extended\nDisallow: /\n\n"
        "User-agent: *\nAllow: /\n\n"
        f"Sitemap: {sitemap_url}\n",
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
