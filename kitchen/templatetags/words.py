import json

from django import template
from django.utils.crypto import salted_hmac
from django.utils.formats import number_format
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
def editor_scope(request):
    if not request.user.is_authenticated:
        return ""
    return salted_hmac(
        "editor-session", f"{request.user.pk}:{request.session.session_key}"
    ).hexdigest()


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
def registered_email(user):
    from kitchen.email_login import account_key

    return user.is_authenticated and user.email and user.username == account_key(user.email.lower())


@register.filter
def country(code):
    return places.country(code)


@register.simple_tag
def location(code, value=""):
    return places.location(code, value)


def _reading_pair(page, raw, translated):
    from django.utils.html import format_html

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
def line(page, raw):
    if not raw:
        return ""
    return _reading_pair(page, raw, getattr(page, "localized", {}).get(raw))


@register.simple_tag
def memory_line(page, item):
    from kitchen import translations

    # Story translations belong to this memory, even if the recipe contains
    # an identical sentence. Keep both readings for the original-text toggle.
    if not item.public or not getattr(page, "localized", None):
        return item.text
    values = item.translations.get(page.target)
    if not values or not translations.matching_measures([item.text], values):
        return item.text
    return _reading_pair(page, item.text, values[0])


@register.simple_tag
def reading_label(page, raw):
    if getattr(page, "chosen", False):
        return page.localized.get(raw, raw)
    return raw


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


def translation_languages():
    from kitchen.locales import LANGUAGES

    for code, native in sorted(LANGUAGES, key=lambda item: item[0] != "en"):
        local = str(get_language_info(code)["name_translated"])
        if code == "en" and (get_language() or "").startswith("zh"):
            local = "英文"
        yield code.split("-")[0], local, native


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


@register.filter
def display_count(value):
    return number_format(value, force_grouping=True)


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
    return say(zh, one if n == 1 else many).format(n=display_count(n))


@register.inclusion_tag("recipe_editor.html", takes_context=True)
def recipe_editor(context, doc, guest, blank):
    from kitchen import forms, intake, translations
    from kitchen.locales import LANGUAGES

    languages = forms.spoken_languages()
    if doc["language"] and doc["language"] not in dict(languages):
        languages.append((doc["language"], language_name(doc["language"])))
    labels = intake.interview_fields()
    keys = ("notes", "tools", "conditions", "cues", "storage")
    # Keep earlier entries visible and editable without two extra form fields.
    parts = [doc.get("notes", "")]
    for key in ("substitutes", "unknown"):
        if doc.get(key):
            parts.append(f"{labels[key]} · {doc[key]}")
    values = {**doc, "notes": "\n".join(filter(None, parts))}
    notes = [(key, labels[key], forms.fields[key][2], values.get(key, "")) for key in keys]
    return dict(
        **{
            key: context.get(key)
            for key in ("request", "form", "prev", "b", "family_story", "family_photos")
        },
        doc=doc,
        guest=guest,
        blank=blank,
        countries=forms.places(),
        languages=languages,
        LANGUAGES=LANGUAGES,
        draft_id=salted_hmac(
            "editor-document",
            json.dumps(
                [context["request"].path, getattr(context.get("prev"), "pk", None), doc],
                sort_keys=True,
            ),
        ).hexdigest()
        if not guest
        else "",
        translation_fields=translations.RECIPE_TEXT_FIELDS,
        editor_translations=context.get("editor_translations"),
        translation_languages=list(translation_languages()),
        labels=labels,
        notes=notes,
    )


@register.filter
def row_photo(photos, number):
    return photos.get(number) if photos else None


@register.simple_tag
def family_invitation(request):
    from kitchen.invitations import invitation

    return invitation(request.LANGUAGE_CODE, request.headers.get("Accept-Language", ""))


@register.simple_tag
def count_words():
    from kitchen.translations import COUNT_WORDS

    return COUNT_WORDS
