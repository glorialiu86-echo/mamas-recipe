"""Offline operator tool. Use an encrypted volume and stop writes and cleanup first."""

import hashlib
import json
import os
import re
import sqlite3
import sys
from contextlib import closing
from pathlib import Path


def pieces(root):
    db = root / "album.sqlite3"
    yield db, None
    with closing(sqlite3.connect(db.resolve().as_uri() + "?mode=ro", uri=True)) as conn:
        if (
            conn.execute("pragma integrity_check").fetchall() != [("ok",)]
            or conn.execute("pragma foreign_key_check").fetchone()
        ):
            raise ValueError("Invalid database")
        for key, sizes in conn.execute(
            "select key,sizes from kitchen_portrait where state='claimed' order by id"
        ):
            sizes = json.loads(sizes)
            if not re.fullmatch("[a-f0-9]{32}", key) or set(sizes) not in (
                {"base", "thumb"},
                {"base", "thumb", "warm"},
                {"base", "thumb", "mask"},
                {"base", "thumb", "warm", "mask"},
            ):
                raise ValueError("Invalid media reference")
            for part, size in sizes.items():
                yield root / "photos" / key[:2] / key / (part + ".jpg"), size


def digest(file, size):
    if size is not None and file.stat().st_size != size:
        raise ValueError("Object length mismatch")
    with file.open("rb") as src:
        return hashlib.file_digest(src, "sha256").hexdigest()


def verify(root):
    with (root / "checksums").open() as f:
        for file, size in pieces(root):
            if f.readline() != f"{digest(file, size)}  {file.relative_to(root)}\n":
                raise ValueError("Backup failed verification")
        if f.read():
            raise ValueError("Unexpected files in manifest")


def export(root):
    from django.conf import settings

    from kitchen import media
    from ops.snapshot import snapshot

    root.mkdir(mode=0o700)
    snapshot(settings.DATABASES["default"]["NAME"], root / "album.sqlite3")
    with (root / "checksums").open("x") as manifest:
        for file, size in pieces(root):
            name = file.relative_to(root).as_posix()
            if size is not None:
                file.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
                if settings.PHOTO_BUCKET:
                    src = media.s3().get_object(Bucket=settings.PHOTO_BUCKET, Key=name)["Body"]
                else:
                    src = media.local().open(name)
                with src, file.open("xb") as dst:
                    data = src.read(size + 1)
                    dst.write(data)
                checksum = hashlib.sha256(data).hexdigest()
            else:
                checksum = digest(file, None)
            manifest.write(f"{checksum}  {name}\n")
    verify(root)


if __name__ == "__main__":
    os.umask(0o077)
    mode, directory = sys.argv[1:]
    if mode == "export":
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        os.environ["DJANGO_SETTINGS_MODULE"] = "album.settings"
        import django

        django.setup()
        export(Path(directory))
    elif mode == "verify":
        verify(Path(directory))
    else:
        raise SystemExit("Expected export or verify and directory")
    print("Verified database and claimed photos")
