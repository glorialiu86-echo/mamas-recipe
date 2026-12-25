"""Take a consistent, owner-only SQLite snapshot. Never replace a backup."""

import os
import sqlite3
import sys
from contextlib import closing
from pathlib import Path


def snapshot(source, target):
    source = Path(source).resolve(strict=True)
    target = Path(target)
    os.close(os.open(target, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600))
    try:
        with (
            closing(sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)) as src,
            closing(sqlite3.connect(target)) as dst,
        ):
            src.backup(dst)
            if dst.execute("pragma integrity_check").fetchall() != [("ok",)]:
                raise ValueError("Integrity check failed")
    except BaseException:
        target.unlink()
        raise


if __name__ == "__main__":
    snapshot(os.environ["DATABASE"], sys.argv[1])
