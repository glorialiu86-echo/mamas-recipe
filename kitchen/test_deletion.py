import json
from io import BytesIO
from unittest.mock import patch
from zipfile import ZipFile

from django.contrib.auth.models import User
from django.core import mail
from django.core.cache import cache
from django.test import Client, TestCase, override_settings

from . import archive
from .email_login import account_key
from .models import Book, Correspondence, Family, Note, Page, Portrait, PrivateLetter, SearchTag


@override_settings(
    SIGNUP_MAIL_SOCKET="", EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend"
)
class Deletion(TestCase):
    def setUp(self):
        cache.clear()
        self.address = "family@example.org"
        self.owner = User.objects.create_user(account_key(self.address), email=self.address)
        self.home = Family.objects.create(manager=self.owner, name="刘家")
        self.other = Family.objects.create(
            manager=User.objects.create_user("neighbor"), name="邻居"
        )
        self.client.force_login(self.owner)
        self.book = self.home.books.create()
        self.page = self.book.pages.create(
            number=1, doc={"title": "番茄炒蛋", "language": "zh", "cook": ""}
        )
        self.url = self.book.get_absolute_url() + "delete/"
        self.story = self.book.memories.create(kind="story", text="family-story")

    def decision(self):
        return dict(token=self.client.get(self.url).context["token"], confirm="on")

    def test_private(self):
        from . import cover_cache

        photo = Portrait.objects.create(family=self.home, key="f" * 32)
        generated = cover_cache.path(photo.key, "warm")
        generated.parent.mkdir(parents=True, exist_ok=True)
        generated.write_bytes(b"cached")
        self.book.memories.create(kind="photo", portrait=photo)
        self.page.portrait = photo
        self.page.save()
        data = self.decision()
        self.assertEqual(self.client.post(self.url, {"token": data["token"]}).status_code, 404)
        self.assertTrue(generated.exists())
        with self.captureOnCommitCallbacks(execute=True):
            self.assertRedirects(self.client.post(self.url, data), self.home.get_absolute_url())
        self.assertFalse(generated.exists())
        self.assertFalse(Book._base_manager.filter(pk=self.book.pk).exists())
        photo.refresh_from_db()
        self.assertEqual(photo.state, "retired")
        self.assertFalse(mail.outbox)
        self.assertEqual(self.client.post(self.url, data).status_code, 404)

    def test_private_access_and_stale(self):
        data = self.decision()
        visitor = Client()
        visitor.force_login(self.other.manager)
        self.assertEqual(visitor.get(self.url).status_code, 404)
        self.assertEqual(visitor.post(self.url, data).status_code, 404)
        self.assertEqual(Client(enforce_csrf_checks=True).get(self.url).status_code, 302)
        secure = Client(enforce_csrf_checks=True)
        secure.force_login(self.owner)
        self.assertEqual(secure.post(self.url, data).status_code, 403)
        self.book.memories.create(kind="story", text="new")
        self.client.post(self.url, data)
        self.assertTrue(self.home.books.exists())
        data = self.decision()
        self.book.pages.create(number=2, doc={"title": "new"})
        self.client.post(self.url, data)
        self.assertEqual(self.book.pages.count(), 2)

    def test_public_preserve_letters_credits(self):
        self.book.public = True
        self.book.save()
        self.page.approved = True
        self.page.doc.update(cook="爸爸", ingredients=[], steps=[])
        self.page.save()
        self.book.stars.add(self.other)
        branch = self.other.books.create(parent=self.page)
        copy = branch.pages.create(
            number=1, doc=self.page.doc, credits=[{"family": "刘家"}], merged=self.page
        )
        note = Note.objects.create(
            page=self.page, family=self.other, kind="success", result="tasty"
        )
        thread = Correspondence.objects.create(
            page=self.page, requester=self.other, recipient=self.home, state="accepted"
        )
        letter = PrivateLetter.objects.create(thread=thread, sender=self.other, body="hello")
        self.book.pages.create(number=2, doc={"title": "draft"})
        self.assertRedirects(
            self.client.post(self.url, self.decision()), self.home.get_absolute_url()
        )
        for path in [
            self.page.get_absolute_url(),
            self.book.get_absolute_url() + "edit/",
            self.url,
        ]:
            self.assertEqual(self.client.get(path).status_code, 404)
            self.assertEqual(
                Client().get(path).status_code, 404 if path == self.page.get_absolute_url() else 302
            )
        self.assertFalse(self.home.books.exists())
        self.assertFalse(self.other.stars.exists())
        self.assertFalse(SearchTag.objects.filter(page=self.page).exists())
        self.assertFalse(Page.objects.filter(book=self.book).exists())
        self.assertFalse(archive.snapshot(self.home.pk, self.owner.pk)[0]["books"])
        for obj in [copy, note, letter, branch]:
            obj.refresh_from_db()
        self.assertEqual(copy.credits, [{"family": "刘家"}])
        self.assertIsNone(branch.parent_id)
        self.assertEqual(note.page.doc, {})
        self.assertEqual(note.result, "tasty")
        self.assertEqual(letter.body, "hello")

    def test_email_and_download(self):
        self.home.books.create().pages.create(
            number=1, doc={"title": "unrelated", "cook": "", "language": "zh"}
        )
        data = self.decision()
        download = self.client.post(self.url, {"download": "on"})
        self.assertEqual(download.status_code, 200)
        self.assertTrue(self.book.pages.exists())
        self.assertRedirects(
            self.client.post(self.url, {**data, "email": "on", "to": "other@example.org"}),
            self.home.get_absolute_url(),
        )
        self.assertEqual(mail.outbox[0].to, [self.address])
        for raw in [b"".join(download.streaming_content), mail.outbox[0].attachments[0].content]:
            with ZipFile(BytesIO(raw)) as z:
                books = json.loads(z.read("archive.json"))["books"]
                self.assertEqual([b["id"] for b in books], [self.book.pk])
                self.assertEqual(books[0]["memories"][0]["text"], "family-story")
        self.assertFalse(self.home.books.filter(pk=self.book.pk).exists())

    def test_failure_or_concurrent_edit_preserves_recipe(self):
        def update(*args):
            self.book.memories.create(kind="story", text="changed")
            return True

        for effect in [lambda *args: False, update]:
            with patch("kitchen.deletion_email.send", side_effect=effect):
                self.client.post(self.url, {**self.decision(), "email": "on"})
                self.assertTrue(self.book.pages.exists())
