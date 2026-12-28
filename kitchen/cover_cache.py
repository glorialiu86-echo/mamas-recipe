"""Rebuildable private comic covers. The normal picture view owns access control."""

import logging
import os
import re
import shutil
import struct
import tempfile
from io import BytesIO
from pathlib import Path

from django.conf import settings
from django.db import transaction
from django.http import HttpResponse
from PIL import Image

from .cover_render import render

logger = logging.getLogger(__name__)
# Prefix the WebP with dimensions so HTML can reserve space without decoding it.
HEADER = struct.Struct(">HH")
PARTS = ("thumb", "base", "warm")


def path(key, part):
    if part not in PARTS or not re.fullmatch("[0-9a-f]{32}", key or ""):
        raise ValueError("Invalid cover key")
    return Path(settings.PHOTO_ROOT) / "comic-v1" / key[:2] / f"{key}-{part}"


def prepare(key, parts):
    if "mask" not in parts:
        return
    for part in PARTS:
        if part not in parts:
            continue
        target = path(key, part)
        try:
            if target.exists():
                continue
            target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            disk = shutil.disk_usage(target.parent)
            reserve = disk.total // 10 if settings.PHOTO_BUCKET else settings.PHOTO_MIN_FREE
            if disk.free < reserve + 1000000:
                logger.warning("Insufficient space for comic cover")
                return
            image = render(parts[part], parts["mask"])
            if not image:
                continue
            with Image.open(BytesIO(parts[part])) as original:
                data = HEADER.pack(*original.size) + image
            with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as temp:
                try:
                    temp.write(data)
                    temp.close()
                    os.replace(temp.name, target)
                finally:
                    Path(temp.name).unlink(missing_ok=True)
        except (OSError, ValueError, KeyError):
            logger.exception("Could not prepare comic cover")


def dimensions(photo, part):
    if not photo or not photo.key or "mask" not in photo.sizes:
        return None
    try:
        with path(photo.key, part).open("rb") as stream:
            return HEADER.unpack(stream.read(HEADER.size))
    except (OSError, ValueError, struct.error):
        return None


def response(photo, part):
    try:
        with path(photo.key, part).open("rb") as stream:
            stream.seek(HEADER.size)
            data = stream.read()
    except (OSError, ValueError):
        return None
    if data[:4] != b"RIFF" or data[8:12] != b"WEBP":
        return None
    result = HttpResponse(data, content_type="image/webp")
    result["Cache-Control"] = "private, no-store"
    return result


def discard(key):
    if key:
        for part in PARTS:
            path(key, part).unlink(missing_ok=True)


def after_change(book_id):
    # Filesystem changes must not outlive a rolled-back edit.
    transaction.on_commit(lambda: refresh(book_id), robust=True)


def current_parts(photo_id):
    """Keep the latest private edit and the version still visible to visitors."""
    from django.db.models import Exists, OuterRef, Q

    from .models import Page

    later = Page.objects.filter(book_id=OuterRef("book_id"), number__gt=OuterRef("number"))
    pages = Page.objects.filter(portrait_id=photo_id).filter(
        ~Exists(later)
        | (Q(approved=True, book__public=True) & ~Exists(later.filter(approved=True)))
    )
    needed = set()
    for warm, sizes in pages.values_list("warm", "portrait__sizes"):
        needed.update(("thumb", "warm" if warm and "warm" in sizes else "base"))
    return needed


def refresh(book_id):
    from . import archive_media, media
    from .models import Portrait

    photos = Portrait.objects.filter(
        page__book_id=book_id, state="claimed", sizes__has_key="mask"
    ).distinct()
    total = ready = 0
    for photo in photos:
        if not photo.key:
            continue
        needed = current_parts(photo.pk)
        for part in set(PARTS) - needed:
            path(photo.key, part).unlink(missing_ok=True)
        if not needed or media.prohibited(photo.checksum):
            continue
        total += 1
        missing = {part for part in needed if not dimensions(photo, part)}
        if missing:
            parts = {
                part: archive_media._read(photo.key, part, photo.sizes[part])
                for part in missing | {"mask"}
            }
            media.check_bytes(*parts.values())
            prepare(photo.key, parts)
            # Another edit or deletion may have committed during remote I/O.
            for part in missing - current_parts(photo.pk):
                path(photo.key, part).unlink(missing_ok=True)
        if all(dimensions(photo, part) for part in needed):
            ready += 1
    return ready, total
