import json
from pathlib import Path

from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import TestCase

from . import intake, tests
from .models import Book, Family, Memory, Page, Portrait


class Retry(TestCase):
    def setUp(self):
        cache.clear()
        self.family = Family.objects.create(
            manager=User.objects.create_user("recorder"), name="Home"
        )
        self.client.force_login(self.family.manager)
        self.raw = (Path(__file__).parent / "fixtures/chatgpt-draft.txt").read_text()

    def ready_cover(self):
        from . import media

        cover = media.fallback(
            self.family, (Path(__file__).parent / "fixtures/family.jpg").read_bytes(), None
        )
        cover.state = "ready"
        cover.save()
        return cover

    def preview(self, url="/record/"):
        return self.client.post(url, {"import": "", "raw": self.raw}).context["token"]

    def test_public_save_is_idempotent_and_keeps_earlier_memories_private(self):
        doc = json.loads((Path(__file__).parent / "fixtures/chatgpt-measures.txt").read_text())
        doc["recipe"]["memories"] = [dict(kind="story", text="earlier story")]
        self.raw = json.dumps(doc)
        self.client.post("/record/", dict(preview=self.preview()))
        book = Book.objects.get()
        update = book.get_absolute_url() + "edit/"
        doc["recipe"]["memories"][0]["text"] = "new story"
        doc["recipe"]["relation"] = "阿姨"
        cover = self.ready_cover()
        self.raw = json.dumps(doc)
        data = dict(
            preview=self.preview(update),
            pride="我的原话",
            editor_translations=tests.translated_document(dict(intake.unpack(self.raw), pride="我的原话")),
            photo_key=cover.key,
            publish_recipe="on",
            publish_memories="on",
        )
        for _ in range(2):
            self.assertEqual(
                self.client.post(update, data, HTTP_X_ALBUM_SAVE="preview").status_code, 200
            )
        self.assertEqual(book.pages.count(), 2)
        self.assertEqual(book.pages.filter(approved=True).count(), 1)
        story = book.memories.get(portrait=None)
        self.assertEqual(story.text, "earlier story\n\nnew story")
        self.assertFalse(story.public)
        data.pop("publish_memories")
        self.assertEqual(
            self.client.post(update, data, HTTP_X_ALBUM_SAVE="preview").status_code, 409
        )

    def test_partial_recipe_keeps_memory_private(self):
        self.raw = json.dumps(
            {"recipe": {"title": "汤", "memories": [{"kind": "story", "text": "喝完还要添一碗。"}]}}
        )
        token = self.preview()
        response = self.client.post(
            "/record/", dict(preview=token, publish_recipe="on", publish_memories="on")
        )
        self.assertEqual(response.status_code, 400)
        self.assertFalse(Page.objects.exists())
        self.assertFalse(Memory.objects.exists())
        self.client.post(
            "/record/", dict(preview=token, publish_recipe="private", publish_memories="on")
        )
        self.assertFalse(Page.objects.get().approved)
        self.assertFalse(Memory.objects.get().public)

    def test_complete_origin_without_overwriting_interview(self):
        self.raw = (Path(__file__).parent / "fixtures/gemini-ja-zh.txt").read_text()
        headers = {"HTTP_X_ALBUM_SAVE": "preview"}
        token = self.preview()
        data = dict(preview=token, country="CN", region="浙江")
        for bad in [dict(region="US-CA"), dict(region="", no_region="on"), dict(country="")]:
            res = self.client.post("/record/", {**data, **bad}, **headers)
            self.assertEqual(res.status_code, 400)
        self.assertFalse(Page.objects.exists())
        saved = self.client.post("/record/", data, **headers).json()["saved"]
        self.assertEqual(self.client.post("/record/", data, **headers).json()["saved"], saved)
        self.assertEqual(
            self.client.post("/record/", {**data, "region": "北京"}, **headers).status_code, 409
        )
        page = Page.objects.get()
        self.assertEqual((page.doc["country"], page.doc["region"]), ("CN", "浙江"))
        self.assertEqual(page.doc["ingredients"][1]["original"], "两根手指捏一撮")
        self.assertFalse(page.book.public)
        self.assertContains(self.client.get(saved), 'id="release"')

        # A replacement that omits the origin must not silently reuse the old one.
        update = page.book.get_absolute_url() + "edit/"
        preview = self.client.post(update, {"import": "", "raw": self.raw})
        self.assertFalse(preview.context["form"]["country"].value())
        self.assertFalse(preview.context["form"]["region"].value())
        self.client.post(update, dict(preview=preview.context["token"]))
        self.assertFalse(Page.objects.get(number=2).doc["country"])

    def test_fill_only_missing_identity_and_preserve_retry(self):
        self.raw = json.dumps(
            {
                "recipe": {
                    "title": "原菜名",
                    "ingredients": ["TEST"],
                    "country": "CN",
                    "region": "浙江",
                }
            }
        )
        preview = self.client.post("/record/", {"import": "", "raw": self.raw})
        self.assertNotContains(preview, 'name="missing_title"')
        self.assertContains(preview, 'name="missing_cook"')
        self.assertContains(preview, 'name="missing_language"')
        self.assertFalse(preview.context["form"]["missing_language"].value())
        data = dict(
            preview=preview.context["token"],
            missing_cook="外婆",
            missing_title="改名",
            missing_language="zh",
        )
        headers = {"HTTP_X_ALBUM_SAVE": "preview"}
        for invalid in [dict(missing_cook="x" * 81), dict(missing_language="unknown-code")]:
            self.assertEqual(
                self.client.post("/record/", {**data, **invalid}, **headers).status_code, 400
            )
        self.assertFalse(Page.objects.exists())
        saved = self.client.post("/record/", data, **headers).json()["saved"]
        self.assertEqual(self.client.post("/record/", data, **headers).json()["saved"], saved)
        for key in ("missing_cook", "missing_language"):
            self.assertEqual(
                self.client.post("/record/", {**data, key: "en"}, **headers).status_code, 409
            )
        page = Page.objects.get()
        self.assertEqual(
            [page.doc[k] for k in ("title", "cook", "language", "pride")],
            ["原菜名", "外婆", "zh", ""],
        )
        self.assertFalse(page.approved)
        update = page.book.get_absolute_url() + "edit/"
        preview = self.client.post(update, {"import": "", "raw": self.raw})
        self.assertFalse(preview.context["form"]["missing_language"].value())
        self.assertFalse(preview.context["form"]["missing_cook"].value())
        self.client.post(update, dict(preview=preview.context["token"]))
        self.assertFalse(Page.objects.get(number=2).doc["cook"])
        self.assertFalse(Page.objects.get(number=2).doc["language"])

    def test_complete_reply_has_no_extra_inputs(self):
        self.raw = json.dumps(
            {
                "recipe": {
                    "title": "TEST",
                    "cook": "TEST",
                    "country": "CN",
                    "region": "浙江",
                    "language": "zh",
                    "ingredients": ["TEST"],
                }
            }
        )
        preview = self.client.post("/record/", {"import": "", "raw": self.raw})
        self.assertNotContains(preview, 'name="missing_')
        self.assertNotContains(preview, 'id="complete-identity"')
        self.client.post(
            "/record/",
            dict(preview=preview.context["token"], missing_cook="OTHER", missing_language="en"),
        )
        page = Page.objects.get()
        self.assertEqual((page.doc["cook"], page.doc["language"]), ("TEST", "zh"))

    def test_skip_or_add_only_country(self):
        self.raw = json.dumps(dict(recipe=dict(title="TEST")))
        for fill in ({}, {"country": "US"}, {"country": "SG", "no_region": "on"}):
            data = dict(preview=self.preview(), **fill)
            self.assertEqual(self.client.post("/record/", data).status_code, 302)
            doc = Page.objects.latest("pk").doc
            self.assertEqual(doc["country"], fill.get("country", ""))
            self.assertFalse(doc["region"])
            self.assertEqual(doc["no_region"], bool(fill.get("no_region")))

    def test_only_fill_missing_origin(self):
        recipe = dict(title="TEST", country="CN")
        self.raw = json.dumps(dict(recipe=recipe))
        token = self.preview()
        self.client.post("/record/", dict(preview=token, country="US", region="上海"))
        self.assertEqual(Page.objects.get().doc["country"], "CN")
        self.assertEqual(Page.objects.get().doc["region"], "上海")
        self.raw = json.dumps(dict(recipe={**recipe, "region": "上海"}))
        preview = self.client.post("/record/", {"import": "", "raw": self.raw})
        self.assertNotContains(preview, 'id="complete-origin"')
        self.client.post(
            "/record/", dict(preview=preview.context["token"], country="US", region="US-CA")
        )
        self.assertEqual(Page.objects.latest("pk").doc["region"], "上海")

    def test_measure_photo_is_bound_to_the_saved_row_and_version(self):
        self.raw = (Path(__file__).parent / "fixtures/chatgpt-measures.txt").read_text()
        key = "a" * 32
        photo = Portrait.objects.create(family=self.family, key=key, state="ready")
        cover = self.ready_cover()
        data = dict(
            preview=self.preview(),
            pride="原话",
            ingredient_photo="2:" + key,
            editor_translations=tests.translated_document(dict(intake.unpack(self.raw), pride="原话")),
            photo_key=cover.key,
            relation="阿姨",
        )

        def save(**change):
            return self.client.post("/record/", {**data, **change}, HTTP_X_ALBUM_SAVE="preview")

        for change in (
            {"ingredient_photo": "0:" + key},
            {"ingredient_photo": "4:" + key},
            {"ingredient_photo": ["2:" + key, "2:" + key]},
            {"step_photo": "1:" + key},
        ):
            self.assertEqual(save(**change).status_code, 400)
        self.assertFalse(Page.objects.exists())
        photo.refresh_from_db()
        self.assertEqual(photo.state, "ready")

        url = save().json()["saved"]
        self.assertEqual(save().json(), {"saved": url})
        self.assertEqual(save(ingredient_photo="1:" + key).status_code, 409)
        page = Page.objects.get()
        item = Memory.objects.get(kind="measure")
        self.assertEqual((item.ingredient_page, item.ingredient_number), (page, 2))
        self.assertFalse(item.public)
        token = self.client.get(url).context["ingredient_release"][0][-1]
        action = dict(action="publish", cover_release=self.client.get(url).context["cover_token"])
        self.client.post(url + "action/", {**action, "step_release": token})
        page.refresh_from_db()
        self.assertFalse(page.approved)
        self.client.post(url + "action/", {**action, "ingredient_release": token})
        item.refresh_from_db()
        self.assertTrue(item.public)
        public = self.client_class()
        self.assertContains(public.get(url), 'class="ingredient-shot"', count=1)
        self.assertNotContains(public.get(url + "export/"), key)

        update = page.book.get_absolute_url() + "edit/"
        self.client.post(
            update, {"preview": self.preview(update), "pride": "新版", "relation": "阿姨"}
        )
        tests.prepare_english(Page.objects.get(number=2))
        newer = Page.objects.get(number=2).get_absolute_url()
        self.client.post(newer + "action/", {"action": "publish"})
        self.assertNotContains(public.get(newer), item.get_absolute_url())
        self.assertEqual(public.get(item.get_absolute_url()).context["recipe"], page)
        self.client.post(item.get_absolute_url() + "change/", {"action": "hide"})
        self.assertNotContains(public.get(url), item.get_absolute_url())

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
        data = dict(upload_id="f" * 32, sizes=json.dumps({"base": 500, "thumb": 400}))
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
            upload_id="b" * 32,
            sizes=json.dumps({k: len(v) for k, v in parts.items()}),
        )
        url = "/photos/upload/"
        key = self.client.post(url, data).json()["key"]
        self.assertEqual(
            self.client.post(url, {**data, "sizes": '{"base":50,"thumb":50}'}).status_code, 400
        )
        self.assertEqual(self.client.post(url, dict(key=key)).status_code, 400)
        files = {k: SimpleUploadedFile(k + ".jpg", v) for k, v in parts.items()}
        self.assertEqual(self.client.post(url, dict(key=key, **files)).json(), {"ready": True})
        self.assertEqual(self.client.post(url, dict(key=key)).json(), {"ready": True})
        self.assertEqual(self.client.post(url, data).json(), {"ready": True, "key": key})
        self.client.force_login(
            Family.objects.create(
                manager=User.objects.create_user("other"), name="Elsewhere"
            ).manager
        )
        self.assertEqual(self.client.post(url, data).status_code, 400)
        self.assertEqual(self.client.post(url, dict(key=key)).status_code, 400)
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
