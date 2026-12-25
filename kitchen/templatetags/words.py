from django import template
from django.utils.translation import get_language, get_language_info
from django_countries import countries

from kitchen.locales import READING

register = template.Library()


@register.simple_tag
def say(zh, en):
    return (
        zh
        if (get_language() or "").startswith("zh")
        else READING.get(en, {}).get(get_language(), en)
    )


@register.filter
def country(code):
    return dict(countries).get(code, "")


@register.simple_tag
def line(page, raw):
    from django.utils.html import format_html

    if not raw:
        return ""
    translated = getattr(page, "localized", {}).get(raw)
    if not translated:
        return raw
    return format_html(
        '<span class="paired"><span lang="{}" class="reading">{}</span><span class="source" lang="{}">{}</span></span>',
        page.target,
        translated,
        page.doc["language"],
        raw,
    )


@register.simple_tag
def mailbox_alert(family):
    from django.db.models import Q

    from kitchen.models import PrivateLetter

    return (
        family.incoming.filter(
            state="pending", page__book__hidden=False, page__book__public=True, page__approved=True
        ).exists()
        or PrivateLetter.objects.filter(
            Q(thread__requester=family) | Q(thread__recipient=family), opened=False
        )
        .exclude(sender=family)
        .exists()
    )


@register.simple_tag(takes_context=True)
def qr_link(context, path):
    """Build scan targets locally. Keep development machines out of posters."""
    import base64
    import io
    from urllib.parse import urlsplit

    import qrcode

    request = context["request"]
    target = request.build_absolute_uri(path)
    if not request.is_secure() or urlsplit(target).hostname in {"localhost", "127.0.0.1", "::1"}:
        return ""
    buffer = io.BytesIO()
    qrcode.make(target, box_size=6, border=4).save(buffer, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode()


@register.filter
def memory_label(kind):
    from kitchen.memories import labels

    return labels().get(kind, say("家里的照片", "Family photo"))


@register.filter
def language_name(code):
    if not code:
        return ""
    if code.lower() == "zh":
        return "中文"
    try:
        return get_language_info(code.lower())["name_local"]
    except KeyError:
        return code
