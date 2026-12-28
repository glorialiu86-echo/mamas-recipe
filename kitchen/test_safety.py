"""Only inert markers and locally generated solid-colour JPEGs. No provider calls."""

import json
from unittest.mock import patch

from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import CommandError, call_command
from django.test import TestCase

from . import media, safety, test_community, tests, translations
from .models import Family, Memory, Note, Page, PrivateLetter, Report, Tribute
from .safety import Decision
from .test_guest import request_signup_code

DENY = "TEST-BLOCKED-CONTENT"
WAIT = "TEST-REVIEW-CONTENT"
normal = safety.evaluate


def simulated(value):
    fields = list(safety.strings(value))
    if DENY in fields:
        return Decision.BLOCK, "test"
    if any(WAIT in field for field in fields):
        return Decision.REVIEW, "test"
    return normal(value)


@patch("kitchen.safety.evaluate", side_effect=simulated)
class SafetyFlows(TestCase):
    save = tests.Journey.save
    publish = tests.Journey.publish
    share_memory = tests.Journey.share_memory
    case = test_community.Community.case
    submit = test_community.Community.submit

    def setUp(self):
        test_community.Community.setUp(self)

    def test_draft_and_import(self, _):
        payload = {"recipe": {"title": "TEST", "memories": [{"kind": "story", "text": DENY}]}}
        with self.assertLogs("kitchen.safety", level="WARNING") as logs:
            self.client.post("/record/", {**self.form, "pride": DENY})
            self.client.post("/start/", {"raw": json.dumps(payload)})
            self.client.post("/record/", {"import": "", "raw": json.dumps(payload)})
        self.assertNotIn(DENY, str(logs.output))
        self.assertEqual(len(logs.output), 3)
        self.assertFalse(Page.objects.exists())
        self.assertFalse(Memory.objects.exists())
        preview = self.client.post(
            "/record/", {"import": "", "raw": json.dumps({"recipe": {"title": "TEST"}})}
        )
        response = self.client.post(
            "/record/",
            {"preview": preview.context["token"], "pride": DENY},
            HTTP_X_ALBUM_SAVE="preview",
        )
        self.assertEqual(response.status_code, 400)
        self.assertFalse(Page.objects.exists())
        self.assertFalse(Report.objects.exists())

    def test_added_identity_is_checked(self, _):
        preview = self.client.post(
            "/record/", {"import": "", "raw": json.dumps({"recipe": {"ingredients": ["TEST"]}})}
        )
        for field in ("missing_title", "missing_cook"):
            response = self.client.post(
                "/record/",
                {"preview": preview.context["token"], field: DENY},
                HTTP_X_ALBUM_SAVE="preview",
            )
            self.assertEqual(response.status_code, 400)
        self.assertFalse(Page.objects.exists())

    def test_story_and_update(self, _):
        self.save()
        self.publish()
        path = self.p.book.get_absolute_url() + "memories/"
        self.client.post(path, dict(text=DENY))
        self.client.post(
            path,
            {
                "import": "",
                "raw": json.dumps({"recipe": {"memories": [{"kind": "first", "text": DENY}]}}),
            },
        )
        self.assertFalse(Memory.objects.filter(portrait__isnull=True).exists())
        self.client.post(path, dict(text="TEST"))
        m = Memory.objects.get(kind="story")
        self.client.post(m.get_absolute_url() + "change/", dict(action="edit", text=DENY))
        m.refresh_from_db()
        self.assertEqual(m.text, "TEST")
        self.client.post(f"/r/{self.p.book_id}/edit/", {**self.form, "base": 1, "steps": DENY})
        self.assertEqual(Page.objects.count(), 1)
        self.client.post(path, dict(text=WAIT))
        self.assertFalse(Report.objects.exists())
        m = Memory.objects.get(text="TEST\n\n" + WAIT)
        self.share_memory(m)
        self.assertEqual(Report.objects.get().kind, "memory")
        self.assertEqual(self.anon.get(m.get_absolute_url()).status_code, 404)
        self.assertNotContains(self.volunteer.get("/community/"), WAIT)

    def test_local_preflight(self, _):
        self.save()
        self.p.book.memories.create(kind="story", text=DENY)
        with self.assertRaises(CommandError) as exc:
            call_command("review_load", preflight=True)
        self.assertNotIn(DENY, str(exc.exception))
        self.assertFalse(Report.objects.exists())

    def test_reviewed_note_new_photo_risk(self, _):
        self.save()
        self.publish()
        self.guest.post(
            self.url + "action/",
            dict(
                action="note",
                kind="attempt",
                result=WAIT,
                image=tests.sample_image(),
            ),
        )
        note = Note.objects.get()
        self.assertTrue(note.hidden)
        self.op.post(self.case(), dict(action="clear", text="reviewed"))
        note.picture.flagged = True
        note.picture.save(update_fields=["flagged"])
        self.assertEqual(self.guest.post(self.case(), dict(action="share")).status_code, 409)
        self.assertTrue(Note.objects.get().hidden)
        self.assertTrue(Report.objects.filter(state="held", reason="image").exists())

    def test_legacy_and_late_pride(self, _):
        self.save(pride="")
        self.client.post(self.url + "action/", {**tests.publication(self.client, self.p), "pride": DENY})
        self.p.refresh_from_db()
        self.assertFalse(self.p.approved)
        self.assertFalse(self.p.doc["pride"])
        self.p.doc.update(steps=[DENY], pride="TEST")
        self.p.save()
        self.submit()
        self.assertEqual(self.anon.get(self.url).status_code, 404)

    def test_context_and_recheck(self, _):
        self.save(pride=WAIT, story="PRIVATE MEMO")
        self.submit()
        self.submit()
        row = Report.objects.get()
        self.assertEqual((row.reason, row.state), ("safety", "held"))
        self.assertNotContains(self.op.get("/community/"), "PRIVATE MEMO")
        self.assertNotContains(self.volunteer.get("/community/"), WAIT)
        self.client.post(self.case(), dict(action="appeal", text="context"))
        self.op.post(self.case(), dict(action="clear", text="TEST"))
        self.assertEqual(self.anon.get(self.url).status_code, 404)
        with patch("kitchen.safety.evaluate", return_value=(Decision.BLOCK, "test")):
            self.submit()
        self.assertEqual(self.anon.get(self.url).status_code, 404)
        self.publish()
        row.refresh_from_db()
        self.assertEqual([h["after"] for h in row.history], ["appealed", "cleared", "shared"])

    def test_families_letters_recreations(self, _):
        email = "check@example.com"
        self.anon.post(
            "/signup/",
            dict(
                family=DENY,
                username=email,
                nickname="小米粥",
                code=request_signup_code(self.anon, email),
                country="CN",
                authority="on",
                password1="sketchOfAnApple998",
                password2="sketchOfAnApple998",
            ),
        )
        self.assertFalse(Family.objects.filter(name=DENY).exists())
        self.save()
        self.publish()
        path = self.guest.post(self.url + "request/", dict(reason="thanks")).url
        self.client.post(path, dict(action="accept"))
        self.guest.post(path, dict(action="write", body=DENY))
        self.assertFalse(PrivateLetter.objects.exists())
        for extra in [
            dict(kind="success", effect=DENY),
            dict(kind="attempt", result=DENY),
            dict(kind="issue", result=DENY),
        ]:
            self.guest.post(self.url + "action/", {"action": "note", "result": "TEST", **extra})
        self.assertFalse(Note.objects.exists())
        self.guest.post(self.url + "action/", dict(action="note", kind="attempt", result=WAIT))
        self.assertTrue(Note.objects.get().hidden)
        self.op.post(self.case(), dict(action="clear", text="checked"))
        with patch("kitchen.safety.evaluate", return_value=(Decision.BLOCK, "test")):
            self.assertEqual(self.guest.post(self.case(), dict(action="share")).status_code, 409)
        self.assertTrue(Note.objects.get().hidden)

    def test_translation_and_share(self, _):
        self.save()
        self.publish()
        lines = translations.lines(self.p.doc)
        lines[0] = DENY
        self.client.post(self.url + "languages/", dict(bundle=json.dumps({"en": lines})))
        self.p.refresh_from_db()
        self.assertEqual(self.p.translations, {"en": translations.lines(self.p.doc)})
        response = self.client.post(
            self.url + "thanks/setup/", dict(action="preview", relation="custom", custom=DENY)
        )
        self.assertNotContains(response, 'name="token"')
        self.assertFalse(Tribute.objects.exists())

    def test_confirmed_image_reuse(self, _):
        self.save(image=tests.sample_image())
        self.publish()
        item = Memory.objects.get()
        self.share_memory(item)
        from .forms import photo

        raw = photo(tests.sample_image())
        twin = media.fallback(self.home, raw, None)
        self.anon.post(f"/community/report/memory/{item.pk}/", dict(reason="TEST PHOTO"))
        self.op.post(self.case(), dict(action="remove", text="TEST", prohibit="yes"))
        self.assertTrue(media.prohibited(twin.checksum))
        self.assertEqual(self.client.get(item.get_absolute_url() + "image/").status_code, 404)
        with self.assertRaises(ValidationError):
            media.fallback(self.home, raw, None)
        parts = media.variants(raw)
        obj = media.reserve(self.home, {k: len(v) for k, v in parts.items()})
        result = self.client.post(
            "/photos/upload/",
            dict(
                key=obj.key,
                **{k: SimpleUploadedFile(k + ".jpg", v, "image/jpeg") for k, v in parts.items()},
            ),
        )
        self.assertEqual(result.status_code, 400)
        obj.refresh_from_db()
        self.assertEqual(obj.state, "pending")
        self.client.post(self.case(), dict(action="appeal", text="test"))
        self.assertTrue(media.prohibited(twin.checksum))
        self.op.post(self.case(), dict(action="clear", text="TEST correction"))
        self.assertFalse(media.prohibited(twin.checksum))
        self.assertEqual(self.anon.get(item.get_absolute_url() + "image/").status_code, 404)


class ContextTests(TestCase):
    def test_normal(self):
        for text in [
            "狗狗生日蛋糕",
            "猫咪饼干",
            "热狗",
            "手指饼干",
            "人形姜饼",
            "万圣节仿人体造型蛋糕",
            "邪恶爸爸菜谱",
            "吃了这个可以读博！",
            "好吃到我想报警",
            "奶奶的历史故事",
            "预防食物中毒",
            "误食有毒蘑菇应及时就医",
            "提醒家人防范诈骗",
            "食品安全讨论",
            "禁止野生动物交易",
            "Food poisoning prevention",
            "Devil’s food cake",
            "Bloody Mary",
            "Death by chocolate",
            "I love my dad’s killer hot sauce",
        ]:
            with self.subTest(text=text):
                self.assertEqual(safety.evaluate(text)[0], Decision.ALLOW)

    def test_signals(self):
        self.assertEqual(safety.evaluate("TEST 禁止出售保护动物")[0], Decision.REVIEW)
        self.assertEqual(safety.evaluate("TEST 出售保护动物")[0], Decision.BLOCK)
        self.assertEqual(safety.evaluate("TEST ＳＥＬＬ protected wildlife")[0], Decision.BLOCK)
