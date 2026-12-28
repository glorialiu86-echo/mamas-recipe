"""The recipe editor saves family memories only with the final revision."""

import json
from pathlib import Path

from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import TestCase

from . import intake, media, memories, tests
from .models import Family, Memory, Portrait


class EditorMemories(TestCase):
    def setUp(self):
        cache.clear()
        self.owner = Family.objects.create(
            manager=User.objects.create_user("cook"), name="Home", has_published=True
        )
        self.client.force_login(self.owner.manager)
        self.book = self.owner.books.create(public=True)
        fixtures = Path(__file__).parent / "fixtures"
        self.picture = (fixtures / "family.jpg").read_bytes()
        cover = media.fallback(self.owner, self.picture, None)
        self.cover = self.book.memories.create(kind="photo", portrait=cover, public=True)
        doc = intake.unpack((fixtures / "chatgpt-measures.txt").read_text())
        doc.update(pride="我家的花碗", relation="阿姨")
        self.page = self.book.pages.create(number=1, approved=True, doc=doc, portrait=cover)
        self.story = self.book.memories.create(kind="story", text="花碗")
        self.photo = self.book.memories.create(
            kind="photo", portrait=media.fallback(self.owner, self.picture, None)
        )
        self.url = self.book.get_absolute_url() + "edit/?revise=1"
        self.params = {
            "preview": self.client.get(self.url).context["token"],
            "pride": doc["pride"],
            "publish_memories": "on",
            "relation": doc["relation"],
        }

    def submit(self, **data):
        return self.client.post(self.url, {**self.params, **data}, HTTP_X_ALBUM_SAVE="preview")

    def test_explicit_sharing_only_and_idempotent_photo_upload(self):
        upload = media.fallback(self.owner, self.picture, None)
        upload.state = "ready"
        upload.save()
        self.book.agreements.add(self.owner)
        changes = {
            "family_photo": upload.key,
            "publish_recipe": "on",
            "editor_translations": tests.translated_document(self.page.doc),
            "alignment": "neutral",
            "memory_change": [f"{self.photo.pk}:1:public:", f"{self.story.pk}:1:private:蓝色花碗"],
        }
        first = self.submit(**changes)
        self.assertEqual(first.status_code, 200)
        self.assertEqual(self.submit(**changes).json(), first.json())
        self.assertEqual(self.submit(**{**changes, "memory_change": []}).status_code, 409)
        self.assertTrue(self.book.latest.approved)
        self.assertFalse(self.book.agreements.exists())
        self.assertEqual(self.book.pages.count(), 2)
        self.assertTrue(Memory.objects.get(portrait=upload).public)
        self.assertTrue(Memory.objects.get(pk=self.photo.pk).public)
        self.assertFalse(Memory.objects.get(text="蓝色花碗").public)

    def test_publish_selected_cover_without_subject_detection(self):
        chosen = (Path(__file__).parent / "fixtures/dish.jpg").read_bytes()
        upload = media.fallback(self.owner, chosen, None)
        upload.state = "ready"
        upload.save()
        fields = dict(
            publish_recipe="on", editor_translations=tests.translated_document(self.page.doc)
        )
        self.assertEqual(self.submit(remove="on", **fields).status_code, 400)
        self.assertEqual(self.submit(photo_key=upload.key, **fields).status_code, 200)
        self.assertTrue(self.book.latest.approved)
        self.assertEqual(self.book.latest.portrait_id, upload.pk)

    def test_translation_bound_to_current_revision(self):
        payload = json.loads(tests.translated_document(self.page.doc))
        self.assertEqual(self.submit(publish_recipe="on").status_code, 400)
        for invalid in (
            dict(payload, language="it"),
            dict(payload, source=["旧菜名", *payload["source"][1:]]),
            dict(payload, bundle={"fr": ["wrong line count"]}),
        ):
            self.assertEqual(self.submit(editor_translations=json.dumps(invalid)).status_code, 400)
        french = dict(payload, bundle={"fr": payload["source"]})
        refused = self.submit(publish_recipe="on", editor_translations=json.dumps(french))
        self.assertEqual(refused.status_code, 400)
        self.assertEqual(self.book.pages.count(), 1)
        payload["bundle"]["en"][0] = "Rice in a small bowl"
        self.assertEqual(self.submit(editor_translations=json.dumps(payload)).status_code, 200)
        self.assertEqual(self.book.latest.translations, payload["bundle"])
        payload["bundle"]["en"][0] = "A different title"
        self.assertEqual(self.submit(editor_translations=json.dumps(payload)).status_code, 409)

    def test_english_original_needs_no_translation(self):
        doc = dict(self.page.doc, language="en-GB")
        doc.pop("pride")
        reply = self.submit(publish_recipe="on", edited_recipe=json.dumps({"recipe": doc}))
        self.assertEqual(reply.status_code, 200)
        self.assertTrue(self.book.latest.approved)
        self.assertEqual(self.book.latest.translations, {})

    def test_private_save_deletes_only_selected_item(self):
        changes = [f"{self.photo.pk}:1:delete:", f"{self.story.pk}:1:public:大花碗"]
        self.assertEqual(self.submit(memory_change=changes).status_code, 200)
        self.assertFalse(Memory.objects.filter(pk=self.photo.pk).exists())
        self.assertEqual(Portrait.objects.get(pk=self.photo.portrait_id).state, "retired")
        self.assertFalse(Memory.objects.get(text="大花碗").public)
        self.assertTrue(Memory.objects.get(pk=self.cover.pk).public)

    def test_wrong_book_stale_or_recipe_photo_rolls_back_entire_edit(self):
        other = self.owner.books.create().memories.create(text="别的菜", kind="story")
        measure = self.book.memories.create(kind="measure", portrait=Portrait.objects.create())
        step = self.book.memories.create(
            step_page=self.page, step_number=1, kind="photo", portrait=Portrait.objects.create()
        )
        self.assertEqual(set(memories.family_items(self.book)), {self.story, self.photo})
        for item in (other, self.cover, step, measure, self.photo):
            revision = 2 if item == self.photo else 1
            changes = [f"{self.story.pk}:1:delete:", f"{item.pk}:{revision}:delete:"]
            self.assertEqual(self.submit(memory_change=changes).status_code, 409)
            self.assertTrue(Memory.objects.filter(pk=self.story.pk).exists())
            self.assertTrue(Memory.objects.filter(pk=item.pk).exists())
            self.assertEqual(self.book.pages.count(), 1)

    def test_private_photo_only_draft_shows_uploaded_photo_to_owner(self):
        upload = media.fallback(self.owner, self.picture, None)
        upload.state = "ready"
        upload.save()
        saved = self.client.post(
            "/record/",
            {
                "preview": self.client.get("/record/?blank=1").context["token"],
                "edited_recipe": json.dumps({"format": "mama/1", "recipe": {}}),
                "family_photo": upload.key,
            },
            HTTP_X_ALBUM_SAVE="preview",
        )
        item = Memory.objects.get(portrait=upload)
        self.assertContains(self.client.get(saved.json()["saved"]), item.get_absolute_url())
        self.client.logout()
        self.assertEqual(self.client.get(item.get_absolute_url() + "image/").status_code, 404)

    def test_save_all_languages_from_editor_before_tools_was_translatable(self):
        from . import translations

        doc = dict(self.page.doc, tools="铁锅", notes="灶上炒")
        source = translations.lines(dict(doc, tools=""))
        bundle = {
            code: [f"{code} {s}" for s in source] for code in "en fr de it es pt ja ko".split()
        }
        response = self.submit(
            publish_recipe="on",
            edited_recipe=json.dumps({"recipe": doc}),
            editor_translations=json.dumps(dict(source=source, language="zh", bundle=bundle)),
        )
        self.assertEqual(response.status_code, 200, response.content)
        page = self.book.latest
        self.assertTrue(page.approved)
        self.assertEqual(page.doc["tools"], "铁锅")
        for code, translated in bundle.items():
            self.assertEqual(
                translations.family_lines(page, code),
                {**dict(zip(source, translated)), "铁锅": "铁锅"},
            )

    def test_translation_saved_on_private_memory_without_entering_recipe(self):
        payload = json.loads(tests.translated_document(self.page.doc))
        payload["story"] = {
            "text": self.story.text,
            "memory": f"{self.story.pk}:{self.story.revision}",
            "bundle": {"en": ["A patterned bowl"]},
        }
        self.assertEqual(self.submit(editor_translations=json.dumps(payload)).status_code, 200)
        self.story.refresh_from_db()
        self.assertFalse(self.story.public)
        self.assertEqual(self.story.translations, payload["story"]["bundle"])
        self.assertEqual(self.book.latest.translations, payload["bundle"])

    def test_previous_recipe_translation_retains_order_when_tags_added(self):
        from . import translations

        doc = self.page.doc
        doc.update(festivals=["春节"], yield_text="一碗", tools="锅")
        old = translations.lines(doc, extras=False)
        self.page.translations = {"en": ["EN " + text for text in old]}
        reading = translations.family_lines(self.page, "en")
        self.assertEqual([reading[text] for text in old], self.page.translations["en"])
        self.assertEqual(reading["一碗"], "一碗")

    def test_private_story_cannot_be_released_with_recipe_only_translation(self):
        payload = json.loads(tests.translated_document(self.page.doc))
        payload["bundle"]["es"] = payload["bundle"]["en"]
        token = f"{self.story.pk}:{self.story.revision}"
        change = f"{token}:public:{self.story.text}"

        def publish():
            return self.submit(
                memory_change=change, publish_recipe="on", editor_translations=json.dumps(payload)
            )

        self.assertEqual(publish().status_code, 400)
        payload["story"] = {
            "text": self.story.text,
            "memory": token,
            "bundle": {"en": ["Patterned bowl"]},
        }
        self.assertEqual(publish().status_code, 400)
        self.assertEqual(self.book.pages.count(), 1)
        self.story.refresh_from_db()
        self.assertFalse(self.story.public)
        payload["story"]["bundle"]["es"] = ["Cuenco con flores"]
        self.assertEqual(publish().status_code, 200)
        self.story.refresh_from_db()
        self.assertTrue(self.story.public)
        self.assertEqual(self.story.translations, payload["story"]["bundle"])
