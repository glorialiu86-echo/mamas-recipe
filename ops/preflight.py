"""Fail closed on the shared-host systemd deployment. Never create host resources."""

import os
import re
import stat
from pathlib import Path
from urllib.parse import urlsplit

STATE = Path("/var/lib/mamas-recipe")


def require(ok, why):
    if not ok:
        raise SystemExit(why)


def check_volume(folder, limit):
    require(folder.resolve() == folder and folder.is_mount(), f"Missing dedicated mount {folder}")
    info = folder.stat()
    require(
        info.st_uid == os.getuid() and stat.S_IMODE(info.st_mode) == 0o700,
        "Need private service-owned volume",
    )
    fs = os.statvfs(folder)
    require(fs.f_blocks * fs.f_frsize <= limit, "Volume exceeds host budget")
    require(fs.f_bavail * fs.f_frsize > 128 * 1024**2, "Volume low on space")
    return info.st_dev


def check(env):
    host = env.get("HOSTS", "")
    require(
        re.fullmatch(r"[a-z0-9][a-z0-9.-]*\.[a-z]{2,63}", host)
        and not host.endswith((".invalid", ".test", ".example", ".localhost")),
        "Set one independent public hostname",
    )
    require(
        env.get("LOCAL_DEV") != "1" and len(env.get("SECRET_KEY", "")) >= 50,
        "Production settings required",
    )
    require(env.get("DATABASE") == str(STATE / "db/album.sqlite3"), "Dedicated database required")
    require(env.get("PHOTO_ROOT") == str(STATE / "media"), "Dedicated media path required")
    require(
        0 < int(env.get("DB_MAX_BYTES", "2000000000")) <= 2000000000, "Database budget exceeded"
    )
    db = check_volume(STATE / "db", 4 * 1024**3)
    require(
        not Path(env["DATABASE"]).is_symlink() and Path(env["DATABASE"]).is_file(),
        "Migrate private database first",
    )
    if env.get("PHOTO_BUCKET"):
        endpoint = urlsplit(env.get("PHOTO_ENDPOINT", ""))
        require(
            endpoint.scheme == "https"
            and endpoint.hostname
            and not endpoint.username
            and env.get("PHOTO_ACCESS_KEY")
            and env.get("PHOTO_SECRET_KEY"),
            "Dedicated HTTPS object storage credentials required",
        )
    else:
        require(
            check_volume(STATE / "media", 6 * 1024**3) != db, "Separate storage devices required"
        )


if __name__ == "__main__":
    check(os.environ)
