"""Stream a verified portable package over an authenticated channel to an age collector."""

import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

from portable import pieces, restore, snapshot_option, verify


def stream(package, output):
    """Run on the read-only source. Do not send stray files or local path metadata."""
    package = package.resolve(strict=True)
    verify(package)
    with tarfile.open(fileobj=output, mode="w|") as archive:

        def add(path):
            if path.resolve() != path or not path.is_file():
                raise ValueError("Invalid package member")
            member = tarfile.TarInfo(path.relative_to(package).as_posix())
            member.mode = 0o600
            member.size = path.stat().st_size
            with path.open("rb") as source:
                archive.addfile(member, source)

        add(package / "checksums")
        for path, _, _ in pieces(package):
            add(path)


def seal(recipients, destination, command):
    """Run on the collector with only public recipients. Require both processes to succeed."""
    if destination.exists() or destination.is_symlink():
        raise FileExistsError(destination)
    with tempfile.TemporaryDirectory(dir=destination.parent) as scratch:
        temporary = Path(scratch) / "pending"
        with (
            temporary.open("xb") as encrypted,
            subprocess.Popen(command, stdout=subprocess.PIPE, stdin=subprocess.DEVNULL) as source,
        ):
            try:
                with source.stdout:
                    header = source.stdout.read(512)
                    if len(header) != 512 or not header.startswith(b"checksums\0"):
                        raise ValueError("Missing package stream")
                    with subprocess.Popen(
                        ["age", "-e", "-R", str(recipients)],
                        stdin=subprocess.PIPE,
                        stdout=encrypted,
                    ) as encoder:
                        with encoder.stdin:
                            encoder.stdin.write(header)
                            shutil.copyfileobj(source.stdout, encoder.stdin)
                        if encoder.wait():
                            raise RuntimeError("Encryption failed")
            except BaseException:
                if source.poll() is None:
                    source.kill()
                raise
            if source.wait():
                raise RuntimeError("Source transfer failed")
            encrypted.flush()
            os.fsync(encrypted.fileno())
        # Atomic publication without replacing a concurrent backup.
        os.link(temporary, destination)


def unpack(source, package):
    with tarfile.open(fileobj=source, mode="r|") as archive:
        for member in archive:
            name = member.name
            if (
                not member.isfile()
                or member.issparse()
                or member.size < 0
                or not re.fullmatch(
                    r"checksums|album\.sqlite3|photos/[a-f0-9]{2}/[a-f0-9]{32}/(base|warm|thumb|mask)\.jpg",
                    name,
                )
            ):
                raise ValueError("Unexpected package member")
            path = package / name
            path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            with archive.extractfile(member) as data, path.open("xb") as target:
                shutil.copyfileobj(data, target)


def recover(identity, encrypted, target, *, snapshot=None):
    """Use a protected offline volume. Never publish partially decrypted output."""
    if target.exists() or target.is_symlink():
        raise FileExistsError(target)
    with tempfile.TemporaryDirectory(dir=target.parent) as scratch:
        package = Path(scratch)
        with subprocess.Popen(
            ["age", "-d", "-i", str(identity), str(encrypted)],
            stdout=subprocess.PIPE,
            stdin=subprocess.DEVNULL,
        ) as decoder:
            with decoder.stdout:
                unpack(decoder.stdout, package)
                # Tar can reach its end marker before age has checked the last chunk.
                while decoder.stdout.read(65536):
                    pass
            if decoder.wait():
                raise RuntimeError("Decryption failed")
        restore(package, target, snapshot=snapshot)


if __name__ == "__main__":
    os.umask(0o077)
    args = sys.argv[1:]
    if len(args) == 2 and args[0] == "stream" and not sys.stdout.isatty():
        stream(Path(args[1]), sys.stdout.buffer)
    elif len(args) >= 4 and args[0] == "seal":
        seal(Path(args[1]), Path(args[2]), args[3:])
    elif len(args) >= 4 and args[0] == "recover":
        recover(*map(Path, args[1:4]), snapshot=snapshot_option(args[4:]))
    else:
        raise SystemExit(
            "Usage: offsite.py stream PACKAGE | seal RECIPIENTS NEW_ARCHIVE COMMAND ... | recover IDENTITY ARCHIVE NEW_DIRECTORY [--snapshot DATABASE TRUSTED_SHA256]"
        )
