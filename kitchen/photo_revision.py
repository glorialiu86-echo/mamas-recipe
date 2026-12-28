"""Keep row photos on their exact recipe revision and visibility decision."""

import hashlib
import re

from botocore.exceptions import BotoCoreError, ClientError
from django.conf import settings
from django.core import signing
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q

from . import archive_media, media, memories
from .templatetags.words import say as t


@transaction.atomic
def copy_photo(family, portrait):
    """Copy an owned image, including thumbnail, warm and mask, to a new private key."""
    try:
        if (
            not portrait.pk
            or portrait.family_id != family.pk
            or portrait.state != "claimed"
            or not re.fullmatch(r"[0-9a-f]{32}", portrait.key or "")
            or media.prohibited(portrait.checksum)
        ):
            raise ValueError
        photo = media.reserve(family, portrait.sizes)
        parts = {
            part: archive_media._read(portrait.key, part, size)
            for part, size in portrait.sizes.items()
        }
        checksum = hashlib.sha256(parts["base"]).hexdigest()
        if portrait.checksum and portrait.checksum != checksum:
            raise ValueError
        media.check_bytes(*parts.values())
        if settings.PHOTO_BUCKET:
            storage = media.s3()
            for part, data in parts.items():
                storage.put_object(
                    Bucket=settings.PHOTO_BUCKET,
                    Key=media.path(photo.key, part),
                    Body=data,
                    ContentType="image/jpeg",
                    CacheControl="private, no-store",
                )
        else:
            media.put_local(photo.key, parts)
    except (ValueError, OSError, BotoCoreError, ClientError, archive_media.ArchiveMediaError):
        raise ValidationError(
            t("这张照片无法保存，请换一张。", "This photo cannot be saved. Choose another.")
        ) from None
    photo.checksum = checksum
    photo.flagged = portrait.flagged
    photo.state = "claimed"
    photo.save(update_fields=["checksum", "flagged", "state"])
    return photo


def _rows(request, page):
    if not page or page.book.family.manager_id != request.user.pk:
        return
    items = page.book.memories.filter(
        Q(step_page=page) | Q(ingredient_page=page),
        portrait__family=page.book.family,
        portrait__state="claimed",
    ).select_related("portrait")
    for item in items:
        slot = "step" if item.step_page_id == page.pk else "ingredient"
        number = getattr(item, f"{slot}_number")
        if number and 1 <= number <= len(page.doc.get(slot + "s", [])):
            yield slot, number, item


def _identity(request, item, page):
    return [*memories.preview_identity(request, item, page), item.public]


def previews(request, page):
    return [
        {
            "slot": slot,
            "number": number,
            "id": item.pk,
            "token": signing.dumps(_identity(request, item, page), salt="recipe-row-photo"),
            "src": item.get_absolute_url() + "image/?thumb=1",
            "public": item.public and page.approved and page.book.public and not page.book.hidden,
            "label": t("公开", "Public"),
            "remove": t("移除照片", "Remove photo"),
        }
        for slot, number, item in _rows(request, page)
    ]


def carry(request, page, doc, images):
    """Map old signed photo IDs to new 1-based positions after row deletion."""
    choices = request.POST.getlist("prior_photo")
    if not choices:
        return {}
    available = {item.pk: (slot, item) for slot, _, item in _rows(request, page)}
    selected = {}
    for choice in choices:
        match = re.fullmatch(r"([1-9][0-9]{0,18}):([1-9][0-9]{0,2}):([01]):(.+)", choice)
        if not match or int(match[1]) not in available:
            raise ValidationError(t("请重新选图", "Reselect the photo"))
        slot, item = available.pop(int(match[1]))
        number = int(match[2])
        row = (slot, number)
        # Keep the same lifetime as the editor preview. A later change to the
        # original photo or its visibility still invalidates this selection.
        try:
            identity = signing.loads(match[4], salt="recipe-row-photo", max_age=86400)
        except signing.BadSignature:
            identity = None
        if (
            number > len(doc.get(slot + "s", []))
            or row in images
            or row in selected
            or identity != _identity(request, item, page)
        ):
            raise ValidationError(
                t("记录已变，请回相册重新确认。", "This entry changed. Check the album again.")
            )
        selected[row] = (item.portrait, match[3] == "1")
    return {
        row: (copy_photo(page.book.family, portrait), share)
        for row, (portrait, share) in selected.items()
    }
