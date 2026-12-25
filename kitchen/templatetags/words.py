from django import template
from django.utils.translation import get_language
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
