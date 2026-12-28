"""Send a private, single-dish backup before deletion."""

import json
import socket
from tempfile import TemporaryFile

from django.conf import settings
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.mail import EmailMessage

from . import archive, community
from .email_login import Address, account_key
from .models import Family

MAX_ARCHIVE = 6 * 1024 * 1024


def deliver(address, content):
    if settings.SIGNUP_MAIL_SOCKET:
        header = json.dumps({"email": address, "archive_bytes": len(content)}).encode()
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
            client.settimeout(22)
            client.connect(settings.SIGNUP_MAIL_SOCKET)
            client.sendall(header + b"\n")
            client.sendall(content)
            with client.makefile("rb") as reply:
                return reply.readline(16) == b"OK\n"
    if settings.EMAIL_BACKEND != "django.core.mail.backends.locmem.EmailBackend":
        return False
    message = EmailMessage("Mama’s Recipe", "Private recipe archive", to=[address])
    message.attach("mamas-recipe.zip", content, "application/zip")
    return message.send() == 1


def send(request, book):
    user = request.user
    if not user.is_authenticated or not user.is_active or not book.pk:
        return False
    try:
        address = Address().clean(user.email)
    except ValidationError:
        return False
    if user.username != account_key(address) or book.family.manager_id != user.pk:
        return False
    if (
        not cache.add(f"archive-mail:{user.pk}", True, 60)
        or community.limited(f"archive-mail-hour:{user.pk}", 5, 3600)
        or community.limited("archive-mail-ip:" + request.writer_key, 10, 3600)
        or not archive._builder.acquire(blocking=False)
    ):
        return False
    try:
        with TemporaryFile() as output:
            archive.write_archive(output, book.family_id, user.pk, book_id=book.pk)
            if output.tell() > MAX_ARCHIVE:
                return False
            output.seek(0)
            return deliver(address, output.read())
    except (Family.DoesNotExist, archive.ArchiveMediaError, OSError):
        return False
    finally:
        archive._builder.release()
