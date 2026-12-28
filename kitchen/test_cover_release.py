"""One publication step with two independent, revocable visibility decisions."""

import time
from unittest.mock import patch

from django.test import TestCase

from . import tests
from .models import Confirmation, Report


class ReleasePreview(TestCase):
    save = tests.Journey.save
    share_memory = tests.Journey.share_memory

    def setUp(self):
        tests.Journey.setUp(self)
        self.save(image=tests.sample_image(), story="PRIVATE STORY")
        tests.prepare_english(self.p)
        self.photo = self.p.book.memories.get(kind="photo")
        self.change = self.photo.get_absolute_url() + "change/"
        self.token = self.client.get(self.url).context["cover_token"]
        self.assertTrue(self.token)

    def send(self, **extra):
        return self.client.post(
            self.url + "action/",
            {"action": "publish", "cover_release": self.token, **extra},
        )

    def check_private(self):
        self.photo.refresh_from_db()
        self.assertFalse(self.photo.public)
        self.assertEqual(self.anon.get(self.photo.get_absolute_url() + "image/").status_code, 404)
        self.assertEqual(self.anon.get(self.url + "picture/?shared=1").status_code, 404)
        self.assertFalse(
            self.p.book.memories.exclude(pk=self.photo.pk).filter(public=True).exists()
        )

    def test_explicit_release_and_separate_withdrawal(self):
        self.assertEqual(self.send().status_code, 302)
        self.assertEqual(self.anon.get(self.url + "picture/?shared=1").status_code, 200)
        self.assertNotContains(self.anon.get(self.url), "PRIVATE STORY")
        self.assertNotContains(self.anon.get(self.url), self.token)
        self.assertTrue(
            Confirmation.objects.filter(
                purpose="photo-public", family=self.home, subject=self.photo.portrait_id
            ).exists()
        )
        self.client.post(self.change, dict(action="hide"))
        self.check_private()
        self.assertEqual(self.anon.get(self.url).status_code, 200)

    def test_stale_or_wrong_preview_cannot_publish(self):
        album_token = self.client.post(self.change, dict(action="check-delete")).context[
            "delete_token"
        ]
        for bad in ("on", album_token, self.token + "x"):
            self.send(cover_release=bad)
            self.check_private()
        with patch("django.core.signing.time.time", return_value=time.time() + 1900):
            self.send()
        self.check_private()
        self.photo.revision += 1
        self.photo.save(update_fields=["revision"])
        self.send()
        self.check_private()
        self.assertFalse(Confirmation.objects.filter(purpose="recipe").exists())
        self.assertEqual(self.anon.get(self.url).status_code, 404)

    def test_held_recipe_keeps_photo_private(self):
        self.p.doc["steps"] = ["TEST https://example.org"]
        self.p.save(update_fields=["doc"])
        self.send()
        self.check_private()
        self.assertTrue(Report.objects.filter(kind="page", state="held").exists())
        self.assertFalse(Confirmation.objects.filter(purpose="photo-public").exists())

    def test_held_cover_keeps_the_whole_recipe_private(self):
        self.photo.portrait.flagged = True
        self.photo.portrait.save(update_fields=["flagged"])
        self.send()
        self.check_private()
        self.assertTrue(Report.objects.filter(kind="memory", state="held").exists())
        self.assertEqual(self.anon.get(self.url).status_code, 404)
        self.p.refresh_from_db()
        self.assertFalse(self.p.approved)


class PrivateMemoryRemoval(TestCase):
    save = tests.Journey.save
    publish = tests.Journey.publish
    share_memory = tests.Journey.share_memory

    def setUp(self):
        tests.Journey.setUp(self)
        self.save(image=tests.sample_image(), story="PRIVATE STORY")
        self.photo = self.p.book.memories.get(kind="photo")
        self.story = self.p.book.memories.get(kind="story")

    def change(self, item, action, **values):
        return self.client.post(item.get_absolute_url() + "change/", {"action": action, **values})

    def confirm(self, item):
        preview = self.change(item, "check-delete")
        self.assertEqual(preview.status_code, 200)
        return preview.context["delete_token"]

    def test_owner_can_only_delete_the_previewed_private_revision(self):
        token = self.confirm(self.story)
        url = self.story.get_absolute_url() + "change/"
        self.assertEqual(self.guest.post(url, dict(action="delete", token=token)).status_code, 404)
        self.assertEqual(self.client.get(url).status_code, 405)
        self.assertEqual(self.change(self.photo, "delete", token=token).status_code, 409)
        self.assertEqual(self.change(self.story, "delete").status_code, 409)
        with patch("django.core.signing.time.time", return_value=time.time() + 1900):
            self.assertEqual(self.change(self.story, "delete", token=token).status_code, 409)
        self.assertEqual(self.change(self.story, "edit", text="NEW PRIVATE").status_code, 302)
        self.assertEqual(self.change(self.story, "delete", token=token).status_code, 409)
        token = self.confirm(self.story)
        self.publish()
        self.share_memory(self.story)
        self.assertEqual(self.change(self.story, "check-delete").status_code, 409)
        self.assertEqual(self.change(self.story, "delete", token=token).status_code, 409)
        self.change(self.story, "hide")
        self.story.refresh_from_db()
        self.story.translations = {"en": ["PRIVATE translation"]}
        self.story.save()
        preview = self.change(self.story, "preview")
        self.assertEqual(
            self.change(self.story, "delete", token=preview.context["token"]).status_code, 409
        )
        token = self.confirm(self.story)
        self.assertEqual(self.change(self.story, "delete", token=token).status_code, 302)
        self.assertEqual(self.client.get(self.story.get_absolute_url()).status_code, 404)
        self.assertEqual(self.change(self.story, "delete", token=token).status_code, 404)
        self.assertEqual(self.p.book.memories.get(), self.photo)
        self.assertTrue(
            Confirmation.objects.filter(purpose="story-deleted", subject=self.story.pk).exists()
        )

    def test_cover_deletion_across_versions_and_cleanup(self):
        from datetime import timedelta

        from django.core.management import call_command
        from django.utils import timezone

        from . import media
        from .models import Portrait, Tribute

        self.publish()
        self.change(self.photo, "hide")
        old = self.confirm(self.photo)
        other = self.p.book.pages.create(
            number=2, doc=self.p.doc, approved=True, portrait=self.photo.portrait
        )
        self.assertEqual(self.change(self.photo, "delete", token=old).status_code, 409)
        self.share_memory(self.photo)
        self.photo.refresh_from_db()
        tribute = Tribute.objects.create(
            page=other,
            relation="daughter",
            photo=self.photo,
            revision=self.photo.revision,
            enabled=True,
        )
        self.assertTrue(tribute.shared_photo)
        self.change(self.photo, "hide")
        token = self.confirm(self.photo)
        link = self.photo.get_absolute_url()
        image = self.photo.portrait
        from . import cover_cache

        generated = cover_cache.path(image.key, "thumb")
        generated.parent.mkdir(parents=True, exist_ok=True)
        generated.write_bytes(b"cached")
        with self.captureOnCommitCallbacks(execute=True):
            self.assertEqual(self.change(self.photo, "delete", token=token).status_code, 302)
        self.assertFalse(generated.exists())
        self.assertEqual(self.client.get(link + "image/").status_code, 404)
        tribute.refresh_from_db()
        self.assertIsNone(tribute.photo_id)
        for version in (self.p, other):
            version.refresh_from_db()
            self.assertTrue(version.approved)
            self.assertFalse(version.photo)
            for path in ("picture/", "picture/?thumb=1", "picture/?mask=1", "original/"):
                self.assertEqual(
                    self.client.get(version.get_absolute_url() + path).status_code, 404
                )
            self.assertEqual(self.anon.get(version.get_absolute_url()).status_code, 200)
        self.assertEqual(self.p.book.memories.get(), self.story)
        image.refresh_from_db()
        self.assertEqual(image.state, "retired")
        Portrait.objects.filter(pk=image.pk).update(created=timezone.now() - timedelta(days=2))
        call_command("clean_photos", apply=True)
        self.assertFalse(Portrait.objects.filter(pk=image.pk).exists())
        for part in image.sizes:
            self.assertFalse(media.local().exists(media.path(image.key, part)))
