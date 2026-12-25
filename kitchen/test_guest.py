import json
import time
from pathlib import Path
from unittest.mock import patch

from django.core.cache import cache
from django.test import Client, TestCase

from .models import Family, Memory, Page


class GuestPreview(TestCase):
    def setUp(self):
        cache.clear()
        self.raw = (Path(__file__).parent / "fixtures/chatgpt-draft.txt").read_text()
        self.entry = dict(
            enter="signup",
            username="sample",
            family="Home",
            authority="on",
            country="CN",
            password1="sample-N7g91_aHp!",
            password2="sample-N7g91_aHp!",
        )

    def test_split_prompt_early_draft(self):
        raw = (Path(__file__).parent / "fixtures/chatgpt-split-draft.txt").read_text()
        preview = self.client.post("/start/", {"raw": raw})
        self.assertContains(preview, "回家小碗")
        doc = preview.context["doc"]
        self.assertEqual(doc["cook"], "奶奶")
        self.assertIn("来一点儿", doc["unknown"])
        for key in ("steps", "ingredients", "country", "pride"):
            self.assertFalse(doc[key])
        self.assertFalse(Page.objects.exists())

    def test_household_measure_replies(self):
        from . import protocol

        for name in (
            "chatgpt-measures",
            "gemini-measures",
            "gemini-measures-recheck",
            "gemini-measures-tools",
            "chatgpt-measures-update",
            "gemini-measures-update",
        ):
            with self.subTest(reply=name):
                raw = (Path(__file__).parent / "fixtures" / (name + ".txt")).read_text()
                packet = protocol.parse(raw, interview=True)
                preview = self.client.post("/start/", {"raw": raw}, HTTP_ACCEPT_LANGUAGE="zh-CN")
                doc = preview.context["doc"]
                self.assertFalse(preview.context["gaps"])
                self.assertFalse(doc["pride"])
                self.assertFalse(preview.context["entries"])
                self.assertNotIn("考第一", raw)
                self.assertEqual(doc["ingredients"], packet["recipe"]["ingredients"])
                self.assertContains(preview, "用家里的花碗盛满一碗")
                self.assertContains(preview, "抓一小把")
                self.assertContains(preview, "18 g")
                self.assertContains(preview, "撒一点")
                self.assertEqual(doc["ingredients"][1]["basis"], "measured")
                self.assertEqual(
                    doc["ingredients"][2], dict(name="芝麻", original="撒一点", amount="", unit="")
                )
                self.assertEqual(bool(doc["unknown"]), name == "gemini-measures")
                if name == "gemini-measures-tools":
                    self.assertContains(preview, "花碗，秤")
                if name.endswith("-update"):
                    self.assertContains(preview, "约 90 mL")
                    self.assertContains(preview, "AI 估算")
                    self.assertEqual(doc["ingredients"][3]["basis"], "estimated")
                else:
                    self.assertNotContains(preview, "AI 估算")
        self.assertFalse(Page.objects.exists())
        self.assertFalse(Family.objects.exists())

    def test_private_until_confirmed(self):
        draft = json.loads(self.raw)
        draft["recipe"]["pride"] = "FORGED"
        preview = self.client.post("/start/", dict(raw=json.dumps(draft)))
        self.assertNotContains(preview, "FORGED")
        self.assertContains(preview, "团圆汤")
        self.assertIn("no-store", preview["Cache-Control"])
        self.assertNotIn("团圆汤", str(dict(self.client.session)))
        self.assertFalse(Family.objects.exists())
        entry = dict(self.entry, guest_token=preview.context["token"])
        retry = self.client.post("/start/keep/", {**entry, "password2": "oops"})
        self.assertContains(retry, "团圆汤")
        review = self.client.post("/start/keep/", entry)
        self.assertContains(review, "id_pride")
        self.assertFalse(Page.objects.exists())
        self.assertNotIn("guest_preview", self.client.session)
        saved = self.client.post("/record/", dict(preview=review.context["token"]))
        self.assertEqual(saved.status_code, 302)
        story = Memory.objects.get()
        self.assertFalse(story.public)
        self.assertEqual(story.kind, "interview")
        self.assertNotIn(story.text, str(Page.objects.get().doc))
        self.assertFalse(Page.objects.get().doc["pride"])

    def test_expiry_and_binding(self):
        self.assertEqual(
            Client(enforce_csrf_checks=True).post("/start/", {"raw": self.raw}).status_code, 403
        )
        token = self.client.post("/start/", dict(raw=self.raw)).context["token"]
        entry = dict(self.entry, guest_token=token)
        self.assertRedirects(Client().post("/start/keep/", entry), "/start/")
        self.assertRedirects(
            self.client.post("/start/keep/", {**entry, "guest_token": token + "x"}), "/start/"
        )
        with patch("django.core.signing.time.time", return_value=time.time() + 1802):
            self.assertRedirects(self.client.post("/start/keep/", entry), "/start/")
        self.assertFalse(Family.objects.exists())
        problem = self.client.post("/start/", dict(raw="personal unfinished"))
        self.assertNotIn("personal unfinished", problem.context["repair"])

    def test_shared_login_limit(self):
        for _ in range(5):
            self.assertEqual(self.client.post("/login/").status_code, 200)
            self.assertEqual(self.client.post("/start/keep/", {"enter": "login"}).status_code, 302)
        self.assertEqual(self.client.post("/login/").status_code, 429)
        self.assertEqual(self.client.post("/start/keep/", {"enter": "login"}).status_code, 429)
