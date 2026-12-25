import json
from pathlib import Path

from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import TestCase

from .models import Book, Family, Memory, Page, Portrait


class Retry(TestCase):
    def setUp(self):
        cache.clear()
        self.family = Family.objects.create(
            manager=User.objects.create_user("recorder"), name="Home"
        )
        self.client.force_login(self.family.manager)
        self.raw = (Path(__file__).parent / "fixtures/chatgpt-draft.txt").read_text()

    def preview(self, url="/record/"):
        return self.client.post(url, {"import": "", "raw": self.raw}).context["token"]

    def test_duplicate_private_save(self):
        data = dict(preview=self.preview(), pride="手写")
        first = self.client.post("/record/", data)
        self.assertEqual(first.status_code, 302)
        self.client.post("/record/", data)
        self.assertEqual(Book.objects.count(), 1)
        self.assertEqual(Memory.objects.count(), 1)
        self.assertEqual(Page.objects.count(), 1)
        self.assertFalse(Book.objects.get().public)

    def test_repeat_reservation(self):
        data = dict(
            permission="on", upload_id="f" * 32, sizes=json.dumps({"base": 500, "thumb": 400})
        )
        first = self.client.post("/photos/upload/", data)
        second = self.client.post("/photos/upload/", data)
        self.assertEqual(Portrait.objects.count(), 1)
        self.assertEqual(first.json()["key"], second.json()["key"])

    def test_save_success_response_lost_then_changed(self):
        headers = {"HTTP_X_ALBUM_SAVE": "preview"}
        data = dict(preview=self.preview(), pride="原话")
        saved = self.client.post("/record/", data, **headers).json()["saved"]
        self.assertEqual(self.client.post("/record/", data, **headers).json(), {"saved": saved})
        conflict = self.client.post("/record/", {**data, "pride": "另一次"}, **headers)
        self.assertEqual(conflict.status_code, 409)
        self.assertEqual(conflict.json(), {"existing": saved})
        self.assertEqual(Page.objects.get().doc["pride"], "原话")
        url = Book.objects.get().get_absolute_url() + "edit/"
        new = dict(preview=self.preview(url))
        second = self.client.post(url, new, **headers).json()["saved"]
        self.assertNotEqual(second, saved)
        self.assertEqual(self.client.post(url, new, **headers).json(), {"saved": second})
        self.assertEqual(Page.objects.count(), 2)
        self.assertEqual(self.client.post("/record/", data, **headers).json()["saved"], saved)
        self.client.post("/record/", dict(preview=self.preview()), **headers)
        self.assertEqual(Book.objects.count(), 2)
        self.client.force_login(
            Family.objects.create(
                manager=User.objects.create_user("other"), name="Elsewhere"
            ).manager
        )
        self.assertEqual(self.client.post("/record/", data, **headers).status_code, 400)

    def test_photo_retry_scope_and_expiry(self):
        from datetime import timedelta

        from django.core.files.uploadedfile import SimpleUploadedFile
        from django.utils import timezone

        from .media import variants
        from .tests import sample_image

        parts = variants(sample_image().read())
        data = dict(
            permission="on",
            upload_id="b" * 32,
            sizes=json.dumps({k: len(v) for k, v in parts.items()}),
        )
        url = "/photos/upload/"
        key = self.client.post(url, data).json()["key"]
        self.assertEqual(
            self.client.post(url, {**data, "sizes": '{"base":50,"thumb":50}'}).status_code, 400
        )
        self.assertEqual(self.client.post(url, dict(key=key, permission="on")).status_code, 400)
        files = {k: SimpleUploadedFile(k + ".jpg", v) for k, v in parts.items()}
        self.assertEqual(
            self.client.post(url, dict(key=key, permission="on", **files)).json(), {"ready": True}
        )
        self.assertEqual(
            self.client.post(url, dict(key=key, permission="on")).json(), {"ready": True}
        )
        self.assertEqual(self.client.post(url, data).json(), {"ready": True, "key": key})
        self.client.force_login(
            Family.objects.create(
                manager=User.objects.create_user("other"), name="Elsewhere"
            ).manager
        )
        self.assertEqual(self.client.post(url, data).status_code, 400)
        self.assertEqual(self.client.post(url, dict(key=key, permission="on")).status_code, 400)
        self.client.force_login(self.family.manager)
        Portrait.objects.update(created=timezone.now() - timedelta(minutes=16))
        self.assertEqual(self.client.post(url, data).status_code, 400)
        self.assertEqual(Portrait.objects.count(), 1)

    def test_resume_same_account_only(self):
        path = "/record/resume/"
        self.family.manager.set_password("only-test-password")
        self.family.manager.save()
        self.client.force_login(self.family.manager)
        token = self.preview()
        self.client.logout()
        other = User.objects.create_user("elsewhere", password="only-test-password")
        data = dict(username=other.username, password="only-test-password", preview=token)
        self.assertEqual(self.client.post(path, data).status_code, 400)
        self.assertNotIn("_auth_user_id", self.client.session)
        data["username"] = self.family.manager.username
        self.client.force_login(other)
        self.assertEqual(self.client.post(path, data).status_code, 409)
        self.assertEqual(int(self.client.session["_auth_user_id"]), other.pk)
        self.client.logout()
        self.assertEqual(self.client.post(path, {**data, "preview": token + "!"}).status_code, 400)
        self.assertEqual(self.client.post(path, data).status_code, 200)
        self.assertEqual(int(self.client.session["_auth_user_id"]), self.family.manager_id)
        self.assertFalse(Page.objects.exists())

    def test_existing_preview_survives_upgrade(self):
        from django.core import signing

        from .intake import signed_preview

        original = signing.dumps(
            signed_preview(self.preview())[:4], salt="recipe-preview", compress=True
        )
        data = dict(preview=original)
        self.assertEqual(self.client.post("/record/", data).status_code, 302)
        self.assertEqual(self.client.post("/record/", data).status_code, 409)
        self.assertEqual(Book.objects.count(), 1)

    def test_partial_local_batch(self):
        from unittest.mock import patch

        from . import media

        disk = media.local()
        key = "1" * 32
        parts = {"base": b"base", "thumb": b"thumb"}
        save = disk.save

        def interrupted(name, content):
            if name.endswith("thumb.jpg"):
                raise OSError
            return save(name, content)

        with (
            patch("kitchen.media.local", return_value=disk),
            patch.object(disk, "save", side_effect=interrupted),
            self.assertRaises(OSError),
        ):
            media.put_local(key, parts)
        self.assertFalse(disk.exists(media.path(key, "base")))
        media.put_local(key, parts)
        self.assertTrue(disk.exists(media.path(key, "thumb")))
