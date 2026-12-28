"""Copy one authorized album photo into a private archive."""

import hashlib
import re
from pathlib import Path
from zipfile import ZipFile

from django.conf import settings

from . import media
from .models import Portrait


class ArchiveMediaError(Exception):
    """The caller must discard the incomplete archive."""


def _read(key, part, size):
    if type(size) is not int or not 0 < size <= media.LIMITS[part][1]:
        raise ArchiveMediaError
    name = media.path(key, part)
    if settings.PHOTO_BUCKET:
        response = media.s3().get_object(Bucket=settings.PHOTO_BUCKET, Key=name)
        with response["Body"] as stream:
            if response["ContentType"] != "image/jpeg" or response["ContentLength"] != size:
                raise ArchiveMediaError
            data = stream.read(size + 1)
    else:
        disk = media.local()
        target = Path(disk.path(name))
        if (
            target.resolve(strict=True) != Path(disk.location).resolve() / name
            or not target.is_file()
            or target.stat().st_nlink != 1
        ):
            raise ArchiveMediaError
        with disk.open(name, "rb") as stream:
            data = stream.read(size + 1)
    if len(data) != size:
        raise ArchiveMediaError
    media.validate_jpeg(data, part)
    return data


def write_photo(zipfile: ZipFile, family_id: int, photo: Portrait) -> dict:
    """Caller selects authorized references and calls once per distinct portrait."""
    if (
        not family_id
        or photo.family_id != family_id
        or photo.state != "claimed"
        or not photo.pk
        or not re.fullmatch(r"[0-9a-f]{32}", photo.key or "")
        or not isinstance(photo.sizes, dict)
    ):
        raise ArchiveMediaError
    if media.prohibited(photo.checksum):
        return {"unavailable": "prohibited"}

    # Check all variants before writing any. Migrated photos predate checksum,
    # and warm and mask have no stored digest, so also test the bytes against current bans.
    parts = ["base", *(part for part in ("warm", "mask") if part in photo.sizes)]
    try:
        bodies = {part: _read(photo.key, part, photo.sizes[part]) for part in parts}
    except Exception:
        # Storage errors may include private object keys and endpoint details.
        raise ArchiveMediaError from None
    digests = {part: hashlib.sha256(data).hexdigest() for part, data in bodies.items()}
    if photo.checksum and photo.checksum != digests["base"]:
        raise ArchiveMediaError
    if media.prohibited(*digests.values()):
        return {"unavailable": "prohibited"}

    names = {"base": f"media/{photo.pk}.jpg"}
    for part in parts[1:]:
        names[part] = f"media/{photo.pk}-{part}.jpg"
    for part, data in bodies.items():
        zipfile.writestr(names[part], data)
    return {**names, "sha256": digests}
