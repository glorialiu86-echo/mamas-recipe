"""Offline operator tool. Use an encrypted volume and stop writes and cleanup first."""

import hashlib
import json
import os
import re
import shutil
import sqlite3
import sys
from contextlib import closing
from pathlib import Path


def pieces(root):
    db = root / "album.sqlite3"
    yield db, None, ""
    with closing(sqlite3.connect(db.resolve().as_uri() + "?mode=ro&immutable=1", uri=True)) as conn:
        if (
            conn.execute("pragma integrity_check").fetchall() != [("ok",)]
            or conn.execute("pragma foreign_key_check").fetchone()
        ):
            raise ValueError("Invalid database")
        # Before migration 0010 no upload digest was recorded.
        columns = {row[1] for row in conn.execute("pragma table_info(kitchen_portrait)")}
        checksum = "checksum" if "checksum" in columns else "''"
        for key, sizes, recorded in conn.execute(
            f"select key,sizes,{checksum} from kitchen_portrait where state='claimed' order by id"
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
                if type(size) is not int or size <= 0:
                    raise ValueError("Invalid media size")
                path = root / "photos" / key[:2] / key / (part + ".jpg")
                yield path, size, recorded


def digest(file, size):
    if size is not None and file.stat().st_size != size:
        raise ValueError("Object length mismatch")
    with file.open("rb") as src:
        return hashlib.file_digest(src, "sha256").hexdigest()


def verify(root, *, copy_to=None, index=None):
    # Only manifest-listed, claimed files can enter a recovery tree.
    root = root.resolve(strict=True)
    manifest = root / "checksums"
    if manifest.is_symlink() or not manifest.is_file():
        raise ValueError("Invalid backup manifest")
    with manifest.open() as f:
        for file, size, recorded in pieces(root):
            if file.resolve() != file or not file.is_file():
                raise ValueError("Missing or linked backup file")
            name = file.relative_to(root)
            if copy_to is not None:
                target = copy_to / ("db" if size is None else "media") / name
                target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
                with file.open("rb") as src, target.open("xb") as dst:
                    shutil.copyfileobj(src, dst)
                file = target
            actual = digest(file, size)
            if recorded and name.name == "base.jpg" and actual != recorded:
                raise ValueError("Original photo differs from the recorded upload")
            if f.readline() != f"{actual}  {name}\n":
                raise ValueError("Backup failed verification")
            if index is not None and size is not None and recorded:
                index[name.as_posix()] = (recorded, actual)
        if f.read():
            raise ValueError("Unexpected files in manifest")


def snapshot_option(args):
    if not args:
        return None
    if len(args) != 3 or args[0] != "--snapshot" or not re.fullmatch("[a-f0-9]{64}", args[2]):
        raise SystemExit("Expected --snapshot DATABASE TRUSTED_SHA256")
    return Path(args[1]), args[2]


def check_receipts(archive_db, snapshot_db):
    # Detect a reversed or divergent pair without importing any old grants.
    # An identical receipt history alone cannot establish snapshot freshness.
    query = (
        "select id, family_id, purpose, subject, version, recorded_at "
        "from kitchen_confirmation order by id"
    )
    with (
        closing(sqlite3.connect(archive_db.as_uri() + "?mode=ro&immutable=1", uri=True)) as old,
        closing(
            sqlite3.connect(snapshot_db.resolve().as_uri() + "?mode=ro&immutable=1", uri=True)
        ) as new,
    ):
        current = new.execute(query)
        if any(receipt != next(current, None) for receipt in old.execute(query)):
            raise ValueError("Snapshot lacks the archive's confirmation history")


def recover_snapshot(root, target, source, expected):
    """Never merge old grants. Only verified image bytes come from the older package."""
    if (
        source.is_symlink()
        or not source.is_file()
        or any(Path(str(source) + suffix).exists() for suffix in ("-wal", "-shm", "-journal"))
    ):
        raise ValueError("Require a standalone offline database snapshot")
    db = target / "db"
    db.mkdir(mode=0o700)
    copied = db / "album.sqlite3"
    shutil.copyfile(source, copied)
    if digest(copied, None) != expected:
        raise ValueError("Snapshot differs from the trusted inventory")
    index = {}
    root = root.resolve(strict=True)
    verify(root, index=index)
    check_receipts(root / "album.sqlite3", copied)
    for file, size, recorded in pieces(db):
        if size is None:
            continue
        name = file.relative_to(db)
        cached = index.get(name.as_posix())
        if not recorded or not cached or cached[0] != recorded:
            raise ValueError(
                "Snapshot requires a new or unverified photo. Obtain a complete backup."
            )
        src = root / name
        if src.resolve() != src or not src.is_file():
            raise ValueError("Missing or linked photo")
        dst = target / "media" / name
        dst.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        shutil.copyfile(src, dst)
        if digest(dst, size) != cached[1]:
            raise ValueError("Photo changed during recovery")


def restore(root, target, *, snapshot=None):
    """Prepare an offline working copy. Never write to the backup or a live tree."""
    if target.resolve().is_relative_to(root.resolve(strict=True)):
        raise ValueError("Restore outside the backup")
    target.mkdir(mode=0o700)
    try:
        (target / "media").mkdir(mode=0o700)
        if snapshot is None:
            verify(root, copy_to=target)
        else:
            recover_snapshot(root, target, *snapshot)
        with closing(sqlite3.connect(target / "db/album.sqlite3")) as db:
            db.execute("pragma foreign_keys=on")
            with db:
                db.execute("delete from django_session")
                # The package deliberately excludes unclaimed upload bytes.
                db.execute(
                    "delete from kitchen_portrait where state in ('pending','checking','ready','retired')"
                )
            if db.execute("pragma foreign_key_check").fetchone() or db.execute(
                "pragma integrity_check"
            ).fetchall() != [("ok",)]:
                raise ValueError("Invalid recovered database")
    except BaseException:
        shutil.rmtree(target)
        raise


def export(root, *, reuse=None):
    from django.conf import settings

    from kitchen import media
    from ops.snapshot import snapshot

    # The fresh snapshot alone determines permissions and which objects to include.
    index = {}
    if reuse is not None:
        reuse = reuse.resolve(strict=True)
        if root.resolve().is_relative_to(reuse):
            raise ValueError("Export outside the previous package")
        verify(reuse, index=index)
    root.mkdir(mode=0o700)
    snapshot(settings.DATABASES["default"]["NAME"], root / "album.sqlite3")
    with (root / "checksums").open("x") as manifest:
        for file, size, recorded in pieces(root):
            name = file.relative_to(root).as_posix()
            if size is not None:
                file.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
                cached = index.get(name)
                if cached and cached[0] == recorded:
                    previous = reuse / name
                    if previous.resolve() != previous or not previous.is_file():
                        raise ValueError("Missing or linked previous photo")
                    src = previous.open("rb")
                elif settings.PHOTO_BUCKET:
                    src = media.s3().get_object(Bucket=settings.PHOTO_BUCKET, Key=name)["Body"]
                else:
                    src = media.local().open(name)
                with src, file.open("xb") as dst:
                    data = src.read(size + 1)
                    dst.write(data)
                checksum = hashlib.sha256(data).hexdigest()
                if cached and cached[0] == recorded and checksum != cached[1]:
                    raise ValueError("Previous photo changed during export")
            else:
                checksum = digest(file, None)
            manifest.write(f"{checksum}  {name}\n")
    verify(root)


if __name__ == "__main__":
    os.umask(0o077)
    if len(sys.argv) >= 4 and sys.argv[1] == "restore":
        restore(Path(sys.argv[2]), Path(sys.argv[3]), snapshot=snapshot_option(sys.argv[4:]))
        print("Verified offline copy prepared. Reconcile withdrawals before use.")
        sys.exit(0)
    reuse = None
    if len(sys.argv) == 5 and sys.argv[1] == "export" and sys.argv[3] == "--reuse":
        reuse = Path(sys.argv[4])
    elif len(sys.argv) != 3 or sys.argv[1] not in ("export", "verify"):
        raise SystemExit(
            "Usage: portable.py export NEW_PACKAGE [--reuse OLD_PACKAGE] or verify PACKAGE or restore PACKAGE NEW_DIRECTORY [--snapshot DATABASE TRUSTED_SHA256]"
        )
    mode, directory = sys.argv[1:3]
    if mode == "export":
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        os.environ["DJANGO_SETTINGS_MODULE"] = "album.settings"
        import django

        django.setup()
        export(Path(directory), reuse=reuse)
    else:
        verify(Path(directory))
    print("Verified database and claimed photos")
