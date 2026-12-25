import io
import json

from django.contrib.auth.models import User
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase
from PIL import Image

from .models import Book, Family, Note, Page, Report
from .protocol import parse


def sample_image():
    buffer = io.BytesIO()
    exif = Image.Exif()
    exif[270] = "private-location"
    Image.new("RGB", (80, 80), "#ac4130").save(buffer, "JPEG", exif=exif)
    return SimpleUploadedFile("photo.jpg", buffer.getvalue(), "image/jpeg")


class Journey(TestCase):
    def setUp(self):
        cache.clear()
        self.manager = User.objects.create_user("private-login")
        self.home = Family.objects.create(manager=self.manager, name="TEST household")
        self.other = User.objects.create_user("visitor")
        Family.objects.create(manager=self.other, name="TEST visitor")
        self.client.force_login(self.manager)
        self.guest = Client()
        self.guest.force_login(self.other)
        self.anon = Client()
        self.form = dict(
            pride="测试家庭亲笔",
            title="TEST 饺子",
            cook="TEST 家人",
            language="zh",
            country="CN",
            region="测试省",
            ingredients="TEST | 少许 | 未知",
            steps="待家人示范",
            cues="未知",
            conditions="未测量",
            base=0,
        )

    def save(self, **kwargs):
        response = self.client.post("/record/", {**self.form, **kwargs})
        self.assertEqual(response.status_code, 302)
        self.p = Page.objects.last()
        self.url = self.p.get_absolute_url()

    def publish(self):
        self.client.post(
            self.url + "action/", dict(action="publish", consent="yes", photo_ok="yes")
        )
        self.p.refresh_from_db()
        self.assertTrue(self.p.approved)

    def test_postcard_visibility(self):
        self.save()
        home = self.home.get_absolute_url()
        self.assertNotContains(self.client.get(home), 'class="postcard"')
        self.publish()
        self.assertContains(self.client.get(home), 'data-kind="family"')
        self.assertContains(self.anon.get(self.url), 'data-qr=""')
        with self.settings(ALLOWED_HOSTS=["mama.spectrumlab.tech"]):
            for path in ["/spring/", home, self.url]:
                response = self.anon.get(path, secure=True, HTTP_HOST="mama.spectrumlab.tech")
                self.assertContains(response, 'data-qr="data:image/png;base64,')
                self.assertContains(response, f'data-path="{path}"')
        self.client.post(self.url + "action/", {"action": "withdraw"})
        for path in [self.url, home]:
            self.assertNotContains(self.client.get(path), 'class="postcard"')

    def test_public_permalinks(self):
        self.save(image=sample_image(), permission="on")
        self.publish()
        n = Note.objects.create(
            family=self.other.family, page=self.p, kind="attempt", result='TEST "result" <tag>'
        )
        home = self.home.get_absolute_url()
        paths = [
            self.url,
            self.p.book.get_absolute_url(),
            home,
            home + "honors/",
            self.url + "card/",
            n.get_absolute_url(),
        ]
        for path in paths:
            response = self.anon.get(path + "?ref=private-filter")
            self.assertContains(response, f'property="og:url" content="http://testserver{path}"')
            self.assertContains(response, 'property="og:image"')
            self.assertNotContains(response, "private-login")
        self.assertContains(self.anon.get(paths[-1]), "&lt;tag&gt;")
        for kind, hidden in [("issue", False), ("success", True)]:
            n.kind, n.hidden = kind, hidden
            n.save()
            self.assertEqual(self.anon.get(paths[-1]).status_code, 404)
        n.hidden = False
        n.save()
        self.client.post(self.url + "action/", {"action": "withdraw"})
        for path in paths + [self.url + "picture/"]:
            self.assertEqual(self.anon.get(path).status_code, 404)
        self.assertNotContains(self.client.get(self.url), "og:description")

    def test_permissions(self):
        self.save(image=sample_image(), permission="on", warm="on")
        for who in [self.guest, self.anon]:
            for path in ("", "export/", "picture/", "original/"):
                self.assertEqual(who.get(self.url + path).status_code, 404)
            self.assertEqual(who.get(self.home.get_absolute_url()).status_code, 404)
        self.assertEqual(
            self.guest.post(
                self.url + "action/", {"action": "publish", "consent": "on"}
            ).status_code,
            404,
        )
        for data in ({}, {"consent": "on"}):
            self.client.post(self.url + "action/", {"action": "publish", **data})
            self.assertFalse(Book.objects.get().public)
        self.publish()
        self.assertNotIn(b"private-location", self.anon.get(self.url + "picture/").content)
        self.assertEqual(self.anon.get(self.url + "original/").status_code, 404)
        self.assertIn(b"private-location", self.client.get(self.url + "original/").content)
        self.assertNotContains(self.anon.get(self.url), "private-login")
        self.client.post(self.url + "action/", {"action": "withdraw"})
        for path in ("", "export/", "picture/"):
            self.assertEqual(self.anon.get(self.url + path).status_code, 404)

    def test_versions(self):
        self.save(story="private interview")
        book = self.p.book.get_absolute_url()
        self.client.post(book + "edit/", {**self.form, "base": 1})
        self.assertEqual(
            self.client.post(book + "edit/", {**self.form, "base": 1}).status_code, 409
        )
        self.p = Page.objects.last()
        self.url = self.p.get_absolute_url()
        self.publish()
        self.client.post(book + "edit/", {**self.form, "base": 2, "title": "private next"})
        for path in [book, self.home.get_absolute_url(), "/"]:
            response = self.anon.get(path)
            self.assertContains(response, "TEST 饺子")
            self.assertNotContains(response, "private next")
            self.assertNotContains(response, "private interview")
        self.assertEqual(self.anon.get(book + "v/1/").status_code, 404)
        self.assertEqual(self.anon.get(book + "v/3/").status_code, 404)

    def test_letter_and_export(self):
        self.save()
        self.publish()
        for _ in range(2):
            self.guest.post(self.url + "action/", {"action": "star"})
        self.assertEqual(self.p.book.stars.count(), 1)
        letter = dict(
            action="note",
            kind="success",
            result="TEST result",
            changes="TEST changes",
            country="FR",
            region="TEST",
        )
        self.guest.post(self.url + "action/", letter)
        self.assertFalse(Note.objects.exists())
        letter["consent"] = "on"
        self.assertEqual(self.client.post(self.url + "action/", letter).status_code, 400)
        self.guest.post(
            self.url + "action/", {**letter, "image": sample_image(), "permission": "on"}
        )
        n = Note.objects.get()
        self.assertContains(self.anon.get(self.url), "TEST result")
        exported = parse(self.anon.get(self.url + "export/").content)
        self.assertEqual(exported["responses"][0]["country"], "FR")
        self.assertEqual(exported["recipe"]["ingredients"][0]["amount"], "少许")
        self.assertContains(
            self.guest.post("/record/", {"import": "", "raw": json.dumps(exported)}), "少许"
        )
        self.assertEqual(self.anon.get(self.home.get_absolute_url()).context["success"], 1)
        self.anon.post(self.p.book.get_absolute_url() + "report/", {"reason": "please review"})
        self.assertEqual(Report.objects.count(), 1)
        self.guest.post(self.url + "action/", dict(action="remove", id=n.id))
        self.assertFalse(Note.objects.exists())
        for path in [self.url, self.home.get_absolute_url()]:
            response = self.anon.get(path)
            self.assertEqual(response.context["success"], 0)
            self.assertIsNone(response.context["latest_success"])

    def test_fork_proposal(self):
        self.save()
        self.publish()
        self.guest.post(f"/fork/{self.p.pk}/", {**self.form, "cook": "TEST cook"})
        fork = Book.objects.last()
        self.assertEqual(fork.parent, self.p)
        for a in ["publish", "propose"]:
            self.guest.post(
                fork.latest.get_absolute_url() + "action/", dict(action=a, consent="on")
            )
        merge = self.p.book.get_absolute_url() + f"merge/{fork.pk}/"
        self.assertEqual(self.guest.get(merge).status_code, 404)
        self.assertEqual(self.client.get(merge).status_code, 200)
        self.client.post(merge, {**self.form, "base": 1})
        draft = self.p.book.latest
        self.assertEqual(draft.merged, fork.latest)
        self.assertFalse(draft.approved)
        self.assertEqual(
            parse(self.client.get(draft.get_absolute_url() + "export/").content)["credits"][0][
                "cook"
            ],
            "TEST cook",
        )

    def test_validation(self):
        for bad in [
            dict(pride=""),
            dict(pride="   "),
            dict(region=""),
            dict(image=sample_image()),
            dict(country="BAD"),
            dict(image=SimpleUploadedFile("x.jpg", b"bad"), permission="on"),
        ]:
            self.assertEqual(self.client.post("/record/", {**self.form, **bad}).status_code, 200)
        self.assertEqual(Page.objects.count(), 0)
        self.save(region="", no_region="on", steps="", ingredients="")
        self.client.post(self.url + "action/", dict(action="publish", consent="on"))
        self.assertFalse(Book.objects.get().public)
        self.assertEqual(
            parse(self.client.get(self.url + "export/").content)["recipe"]["steps"], []
        )

    def test_locales_and_csrf(self):
        for path in ["/", "/about/", "/record/", "/mine/", "/schema.json"]:
            self.assertEqual(
                self.client.get(path, follow=True, HTTP_ACCEPT_LANGUAGE="zh-CN").status_code, 200
            )
        self.assertContains(self.anon.get("/", HTTP_ACCEPT_LANGUAGE="zh-CN"), "妈妈")
        self.assertContains(self.anon.get("/", HTTP_ACCEPT_LANGUAGE="en"), "Mama")
        self.assertEqual(Client(enforce_csrf_checks=True).post("/signup/", {}).status_code, 403)

    def test_pride_is_handwritten(self):
        self.save(pride="亲手写的这一句")
        self.publish()
        doc = parse(self.anon.get(self.url + "export/").content)
        self.assertEqual(doc["recipe"]["pride"], "亲手写的这一句")
        self.assertNotContains(self.guest.get(f"/fork/{self.p.pk}/"), "亲手写的这一句")
        doc["recipe"]["pride"] = "machine generated"
        response = self.guest.post("/record/", {"import": "", "raw": json.dumps(doc)})
        self.assertFalse(response.context["form"].initial.get("pride"))
        edit = self.p.book.get_absolute_url() + "edit/"
        self.assertEqual(self.client.get(edit).context["form"].initial["pride"], "亲手写的这一句")
        self.client.post(edit, {**self.form, "base": 1, "pride": ""})
        self.assertEqual(self.p.book.latest.number, 1)

    def test_visitor_language_and_version_locked_translation(self):
        from .translations import lines

        self.save(pride="原话", steps="测试标记 123")
        self.publish()
        path = self.url + "languages/"
        bundle = {"it": ["It " + s for s in lines(self.p.doc)]}
        submit = {"bundle": json.dumps(bundle), "reviewed": "on"}
        self.assertEqual(self.guest.post(path, submit).status_code, 404)
        self.client.post(path, {**submit, "bundle": submit["bundle"].replace("123", "456")})
        self.p.refresh_from_db()
        self.assertEqual(self.p.translations, {})
        self.assertEqual(self.client.post(path, submit).status_code, 302)
        for url in ("/", self.url, self.home.get_absolute_url()):
            self.assertContains(
                self.anon.get(url, HTTP_ACCEPT_LANGUAGE="it-IT,it;q=0.9,en;q=0.8"), "It 原话"
            )
            self.assertNotContains(self.anon.get(url, HTTP_ACCEPT_LANGUAGE="zh-CN"), "It 原话")
        self.assertContains(self.anon.get(self.url, HTTP_ACCEPT_LANGUAGE="it-IT"), "Ingredienti")
        self.assertEqual(
            parse(self.anon.get(self.url + "export/").content)["translations"][0]["lines"],
            bundle["it"],
        )
        self.client.post(self.p.book.get_absolute_url() + "edit/", {**self.form, "base": 1})
        self.assertEqual(self.p.book.latest.translations, {})
        self.client.post(path, {"remove": "1"})
        self.assertNotContains(self.anon.get("/", HTTP_ACCEPT_LANGUAGE="it-IT"), "It 原话")

    def test_public_schema_matches_files(self):
        from pathlib import Path

        from . import protocol

        for name, doc in [("schema", protocol.schema), ("interview.schema", protocol.intake)]:
            self.assertEqual(
                json.loads(
                    (Path(__file__).resolve().parent.parent / "docs" / f"{name}.json").read_text()
                ),
                doc,
            )

    def test_partial_document_then_complete_file(self):
        reply = 'Here it is.\n```json\n{"format":"mama/1","recipe":{"title":"厨房记忆","cook":"奶奶","story":"来一点儿"}}\n```'
        response = self.client.post("/record/", {"import": "", "raw": reply})
        self.assertContains(response, "来一点儿")
        self.assertNotContains(response, "id_ingredients")
        self.assertFalse(Page.objects.exists())
        token = response.context["token"]
        self.guest.post("/record/", {"preview": token, "pride": "wrong household"})
        self.client.post("/record/", {"preview": token, "pride": " "})
        self.assertFalse(Page.objects.exists())
        self.client.post("/record/", {"preview": token, "pride": "我写的这句话"})
        first = Page.objects.get()
        self.assertEqual(first.doc["country"], "")
        self.assertEqual(first.doc["steps"], [])
        self.client.post(
            first.get_absolute_url() + "action/", {"action": "publish", "consent": "yes"}
        )
        self.assertFalse(first.book.public)
        edit = first.book.get_absolute_url() + "edit/"
        doc = {
            "format": "mama/1",
            "recipe": {
                "title": "厨房记忆",
                "cook": "奶奶",
                "language": "zh",
                "country": "CN",
                "region": "测试省",
                "ingredients": [{"name": "待确认", "amount": "少许"}],
                "steps": ["待示范"],
                "conditions": "未知",
                "cues": "未知",
                "pride": "替写",
            },
        }
        uploaded = SimpleUploadedFile("reply.md", json.dumps(doc).encode("utf-8-sig"))
        response = self.client.post(edit, {"import": "", "document": uploaded})
        self.assertContains(response, "我写的这句话")
        self.assertNotContains(response, "替写")
        payload = {"preview": response.context["token"], "pride": "我写的这句话"}
        self.client.post(edit, payload)
        self.assertEqual(self.client.post(edit, payload).status_code, 409)
        self.assertEqual(first.book.pages.count(), 2)
        second = first.book.latest
        self.assertEqual(second.doc["ingredients"][0]["amount"], "少许")
        self.assertEqual(first.doc["story"], "来一点儿")
        self.client.post(
            second.get_absolute_url() + "action/", {"action": "publish", "consent": "yes"}
        )
        self.assertContains(self.anon.get(second.get_absolute_url()), "我写的这句话")
        self.assertEqual(self.anon.get(first.get_absolute_url()).status_code, 404)

    def test_invalid_document_never_saves(self):
        for text in [
            "not a document",
            '{"recipe":{"title":"X","title":"Y"}}',
            '{"recipe":{"title":"X"}}{"recipe":{"title":"Y"}}',
            '{"recipe":{"ingredients":"bad"}}',
            '{"recipe":{"steps":[null]}}',
            '{"recipe":{"title":"missing end"',
            '{"recipe":{"pride":"AI only"}}',
        ]:
            response = self.client.post("/record/", {"import": "", "raw": text})
            self.assertNotIn("token", response.context)
        self.assertFalse(Page.objects.exists())

    def test_republish_does_not_expose_old_images(self):
        self.save(image=sample_image(), permission="on")
        self.publish()
        self.client.post(self.url + "action/", {"action": "withdraw"})
        book = self.p.book
        self.client.post(
            book.get_absolute_url() + "edit/", {**self.form, "base": 1, "remove": "on"}
        )
        self.client.post(
            book.latest.get_absolute_url() + "action/", {"action": "publish", "consent": "yes"}
        )
        self.assertEqual(self.anon.get(book.get_absolute_url()).status_code, 200)
        self.assertEqual(self.anon.get(self.url + "picture/").status_code, 404)
