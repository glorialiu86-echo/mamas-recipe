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
        self.save(image=tests.sample_image(), permission="on", story="PRIVATE STORY")
        self.photo = self.p.book.memories.get(kind="photo")
        self.change = self.photo.get_absolute_url() + "change/"
        self.token = self.client.get(self.url).context["cover_token"]
        self.assertTrue(self.token)

    def send(self, **extra):
        return self.client.post(
            self.url + "action/",
            {"action": "publish", "consent": "on", "cover_release": self.token, **extra},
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
        album_token = self.client.post(self.change, dict(action="preview")).context["token"]
        for bad in ("on", album_token, self.token + "x"):
            self.send(cover_release=bad)
            self.check_private()
        with patch("django.core.signing.time.time", return_value=time.time() + 1900):
            self.send()
        self.check_private()
        self.share_memory(self.photo)
        self.client.post(self.change, dict(action="hide"))
        self.send()
        self.check_private()
        self.assertFalse(Confirmation.objects.filter(purpose="recipe").exists())
        self.assertEqual(self.anon.get(self.url).status_code, 404)

    def test_no_recipe_consent_or_held_recipe_keeps_photo_private(self):
        self.send(consent="")
        self.check_private()
        self.p.doc["steps"] = ["TEST https://example.org"]
        self.p.save(update_fields=["doc"])
        self.send()
        self.check_private()
        self.assertTrue(Report.objects.filter(kind="page", state="held").exists())
        self.assertFalse(Confirmation.objects.filter(purpose="photo-public").exists())

    def test_held_photo_keeps_text_and_no_share_image(self):
        self.photo.portrait.flagged = True
        self.photo.portrait.save(update_fields=["flagged"])
        self.send()
        self.check_private()
        self.assertTrue(Report.objects.filter(kind="memory", state="held").exists())
        self.assertNotIn("image", self.anon.get(self.url).context["structured"])
