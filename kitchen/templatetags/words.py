from django import template
from django.utils.translation import get_language, get_language_info

from kitchen import places
from kitchen.locales import LANGUAGE_NEXT, READING, SAVE_MESSAGES

register = template.Library()


@register.simple_tag
def say(zh, en):
    return (
        zh
        if (get_language() or "").startswith("zh")
        else READING.get(en, {}).get(get_language(), en)
    )


@register.simple_tag
def next_language(code):
    return LANGUAGE_NEXT[code]


@register.simple_tag
def photo_pixels():
    from kitchen.forms import PHOTO_PIXELS

    return str(PHOTO_PIXELS)


@register.simple_tag
def save_messages():
    from django.utils.html import json_script

    lang = get_language()
    messages = {key: row[lang] for key, row in SAVE_MESSAGES.items() if lang in row}
    return json_script(messages, "save-messages") if messages else ""


@register.filter
def country(code):
    return places.country(code)


@register.simple_tag
def location(code, value=""):
    return places.location(code, value)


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
    from urllib.parse import urlsplit

    from ..print_qr import artwork

    request = context["request"]
    target = request.build_absolute_uri(path)
    if not request.is_secure() or urlsplit(target).hostname in {"localhost", "127.0.0.1", "::1"}:
        return ""
    return artwork(target)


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


@register.inclusion_tag("practice.html")
def kitchen_notes(note):
    from kitchen import practice

    return {
        "fields": [
            (say(*label), note.practice[k])
            for k, label in practice.LABELS.items()
            if note.practice.get(k) and k != "actual_yield"
        ],
        "before": note.page.doc.get("yield_text", ""),
        "after": note.practice.get("actual_yield", ""),
        "rows": practice.compare(note.page.doc, note.practice),
    }


@register.simple_tag
def recipe_ld(data):
    from django.utils.html import json_script
    from django.utils.safestring import mark_safe

    # Escape script terminators with Django before changing only the MIME type.
    return mark_safe(
        json_script(data).replace('type="application/json"', 'type="application/ld+json"', 1)
    )


@register.filter
def distinct_measure(item):
    from kitchen.measures import reference

    return item.get("original") and item["original"].strip() != reference(item)


@register.inclusion_tag("alignment.html")
def alignment_picker(value, posting=True):
    from kitchen.alignments import options

    return {"options": options(), "choice": value or "good", "posting": posting}


@register.simple_tag
def honor_count(kind, n):
    if not n:
        return ""
    zh, one, many = {
        "star": ("{n} 颗星", "{n} Star", "{n} Stars"),
        "like": ("{n} 个家庭点赞", "{n} family like", "{n} family likes"),
        "made": ("{n} 次成功复现", "{n} successful recreation", "{n} successful recreations"),
        "place": ("{n} 个国家或地区", "{n} country or territory", "{n} countries or territories"),
    }[kind]
    return say(zh, one if n == 1 else many).format(n=n)


@register.inclusion_tag("recipe_editor.html")
def recipe_editor(doc, guest):
    from kitchen import forms, intake, memories

    languages = forms.spoken_languages()
    if doc["language"] and doc["language"] not in dict(languages):
        languages.append((doc["language"], language_name(doc["language"])))
    labels = intake.interview_fields()
    keys = ("conditions", "yield_text", "cues", "substitutes", "storage", "unknown")
    notes = [(key, labels[key], forms.fields[key][2], doc.get(key, "")) for key in keys]
    return dict(
        doc=doc, guest=guest, countries=forms.places(), languages=languages,
        kinds=memories.labels().items(), labels=labels,
        notes=[row for row in notes if row[-1]],
        extra_notes=[row for row in notes if not row[-1]],
    )


@register.filter
def step_photo(photos, number):
    return photos.get(number) if photos else None
