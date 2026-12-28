import json
from contextlib import closing
from io import BytesIO
from unittest.mock import patch
from zipfile import ZipFile

from django.contrib.auth.models import User
from django.core import mail
from django.core.cache import cache
from django.http import Http404
from django.test import RequestFactory, TestCase, override_settings

from . import archive, deletion_email, media
from .email_login import account_key
from .models import Correspondence, Family
from .tests import sample_image


@override_settings(
    SIGNUP_MAIL_SOCKET="", EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend"
)
class DeletionEmail(TestCase):
    def setUp(self):
        cache.clear()
        self.request = RequestFactory().post("/", {"email": "untrusted@example.org"})
        self.request.writer_key = "test"
        self.address = "owner@example.org"
        self.request.user = User.objects.create(
            username=account_key(self.address), email=self.address
        )
        self.home = Family.objects.create(manager=self.request.user, name="家")
        self.book = self.home.books.create()
        self.book.pages.create(number=1, doc={"title": "旧版"})
        self.page = self.book.pages.create(number=2, doc={"title": "新版"})
        self.friend = Family.objects.create(
            manager=User.objects.create(username="friend"), name="邻"
        )

    def test_only_this_dish(self):
        other = self.home.books.create()
        other.pages.create(number=1, doc={"title": "other-dish"})
        thread = Correspondence.objects.create(
            requester=self.home, recipient=self.friend, page=self.page
        )
        thread.letters.create(sender=self.friend, body="private-letter")
        photo = media.fallback(self.home, sample_image().read(), None)
        self.book.memories.create(kind="photo", portrait=photo, text="故事")
        self.assertTrue(deletion_email.send(self.request, self.book))
        self.assertFalse(deletion_email.send(self.request, self.book))
        (message,) = mail.outbox
        self.assertEqual(message.to, [self.address])
        (attachment,) = message.attachments
        self.assertEqual(attachment.mimetype, "application/zip")
        response = archive.download(self.request, book_id=self.book.pk)
        with closing(response.file_to_stream):
            backup = b"".join(response.streaming_content)
        for payload in (attachment.content, backup):
            with ZipFile(BytesIO(payload)) as z:
                data = json.loads(z.read("archive.json"))
                (book,) = data["books"]
                self.assertEqual([p["doc"]["title"] for p in book["pages"]], ["新版", "旧版"])
                self.assertEqual(book["memories"][0]["text"], "故事")
                self.assertTrue(z.read(book["memories"][0]["photo"]["base"]))
                for path in ("archive.json", "index.html", "family.txt"):
                    self.assertNotIn(b"other-dish", z.read(path))
                    self.assertNotIn(b"private-letter", z.read(path))

    def test_wrong_family_address_and_oversize(self):
        foreign = self.friend.books.create()
        with self.assertRaises(Http404):
            archive.download(self.request, book_id=foreign.pk)
        self.assertFalse(deletion_email.send(self.request, foreign))
        with patch.object(self.request.user, "email", "unverified@example.org"):
            self.assertFalse(deletion_email.send(self.request, self.book))
        with patch.object(deletion_email, "MAX_ARCHIVE", 10):
            self.assertFalse(deletion_email.send(self.request, self.book))
        self.assertFalse(mail.outbox)

    @override_settings(SIGNUP_MAIL_SOCKET="/run/test.sock")
    def test_relay_requires_acknowledgment(self):
        for reply in (b"ERR\n", b"", b"OK\n", TimeoutError()):
            cache.clear()
            with patch("kitchen.deletion_email.socket.socket") as sock:
                client = sock.return_value.__enter__.return_value
                if isinstance(reply, Exception):
                    client.makefile.side_effect = reply
                else:
                    client.makefile.return_value = BytesIO(reply)
                self.assertEqual(deletion_email.send(self.request, self.book), reply == b"OK\n")
                header, body = client.sendall.call_args_list
                self.assertEqual(
                    json.loads(header.args[0]),
                    {"email": self.address, "archive_bytes": len(body.args[0])},
                )
                with ZipFile(BytesIO(body.args[0])) as z:
                    self.assertIsNone(z.testzip())
        self.assertFalse(mail.outbox)
