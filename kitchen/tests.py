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
            region="浙江省",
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
        self.client.post(self.url + "action/", dict(action="publish", consent="yes"))
        self.p.refresh_from_db()
        self.assertTrue(self.p.approved)

    def test_postcard_visibility(self):
        self.save()
        home = self.home.get_absolute_url()
        self.assertNotContains(self.client.get(home), 'class="postcard"')
        self.publish()
        self.assertContains(self.client.get(home), 'data-kind="family"')
        self.assertContains(self.anon.get(self.url), 'data-qr=""')
        with self.settings(ALLOWED_HOSTS=["album.example.org"]):
            for path in ["/spring/", home, self.url]:
                response = self.anon.get(path, secure=True, HTTP_HOST="album.example.org")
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
        for data in ({},):
            self.client.post(self.url + "action/", {"action": "publish", **data})
            self.assertFalse(Book.objects.get().public)
        self.publish()
        self.assertEqual(self.anon.get(self.url + "picture/").status_code, 404)
        shared = self.url + "picture/?shared=1"
        self.assertEqual(self.client.get(shared).status_code, 404)
        self.assertNotContains(self.client.get(self.url + "card/"), shared)
        self.share_memory(self.p.book.memories.get())
        self.assertEqual(self.anon.get(shared).status_code, 200)
        self.assertContains(self.anon.get(self.url + "card/"), shared)
        self.assertEqual(self.anon.get(self.url + "picture/").status_code, 200)
        self.assertNotIn(b"private-location", self.anon.get(self.url + "picture/").content)
        self.assertEqual(self.anon.get(self.url + "original/").status_code, 404)
        self.assertNotIn(b"private-location", self.client.get(self.url + "original/").content)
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
            region="Île-de-France",
        )
        # Public text needs only the send action. A photo always requires explicit permission.
        self.guest.post(self.url + "action/", {**letter, "image": sample_image()})
        self.assertFalse(Note.objects.exists())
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
        self.assertEqual(n.picture.state, "retired")
        for path in [self.url, self.home.get_absolute_url()]:
            response = self.anon.get(path)
            self.assertEqual(response.context["success"], 0)
            self.assertIsNone(response.context["latest_success"])

    def test_import_adaptation_and_pin_proposal(self):
        from . import community

        self.save(pride="ORIGINAL PRIDE", story="PRIVATE STORY", cook="ORIGINAL COOK")
        self.publish()
        url = f"/fork/{self.p.pk}/"
        start = self.guest.get(url)
        self.assertContains(start, 'id="interview-copy"')
        self.assertContains(self.guest.get(url + "?import=1"), f'action="{url}"')
        self.assertNotContains(start, 'id="id_ingredients"')
        self.assertContains(self.guest.get(url + "?manual=1"), 'id="id_ingredients"')
        self.assertIn("少许", start.context["prompt"])
        for text in ["ORIGINAL PRIDE", "PRIVATE STORY", "ORIGINAL COOK", "浙江省"]:
            self.assertNotContains(start, text)
        raw = json.dumps(
            {
                "recipe": {
                    **self.p.doc,
                    "title": "VERSION ONE",
                    "cook": "OTHER COOK",
                    "country": "IT",
                    "region": "Toscana",
                    "language": "it",
                    "pride": "AI PRIDE",
                }
            }
        )
        review = self.guest.post(url, {"raw": raw, "import": ""})
        self.assertContains(review, "VERSION ONE")
        self.assertNotContains(review, "AI PRIDE")
        self.assertNotContains(review, "PRIVATE STORY")
        token = review.context["token"]
        self.guest.post("/record/", {"preview": token})
        self.assertEqual(Book.objects.count(), 1)
        self.guest.post(url, {"preview": token, "pride": "OTHER PRIDE"})
        fork = Book.objects.last()
        first = fork.latest
        self.assertEqual(fork.parent, self.p)
        self.assertFalse(first.approved)
        self.assertEqual(first.credits[0]["cook"], "ORIGINAL COOK")
        self.assertFalse(fork.memories.exists())
        for action in ["publish", "propose"]:
            self.guest.post(first.get_absolute_url() + "action/", dict(action=action, consent="on"))
        self.guest.post(
            fork.get_absolute_url() + "edit/", {**self.form, "title": "VERSION TWO", "base": 1}
        )
        second = fork.latest
        self.guest.post(second.get_absolute_url() + "action/", dict(action="publish", consent="on"))
        merge = self.p.book.get_absolute_url() + f"merge/{fork.pk}/"
        check = self.client.get(merge)
        self.assertContains(check, "VERSION ONE")
        self.assertNotContains(check, "VERSION TWO")
        self.assertNotContains(check, "OTHER PRIDE")
        self.assertContains(check, "ORIGINAL COOK")
        self.assertEqual(check.context["doc"]["country"], "CN")
        self.assertEqual(check.context["doc"]["language"], "it")
        self.assertContains(self.client.get(self.url), first.get_absolute_url())
        self.guest.post(second.get_absolute_url() + "action/", dict(action="propose"))
        stale = self.client.post(merge, {"preview": check.context["token"]})
        self.assertEqual(stale.status_code, 409)
        self.assertEqual(self.p.book.pages.count(), 1)
        check = self.client.get(merge)
        self.assertContains(check, "VERSION TWO")
        community.take_down(second)
        self.assertEqual(self.client.get(merge).status_code, 404)
        self.assertEqual(
            self.client.post(merge, {"preview": check.context["token"]}).status_code, 404
        )
        self.guest.post(first.get_absolute_url() + "action/", dict(action="propose"))
        current = self.client.get(merge)
        data = {"preview": current.context["token"]}
        response = self.client.post(merge, data, HTTP_X_ALBUM_SAVE="preview")
        draft = self.p.book.latest
        self.assertEqual(response.json()["saved"], draft.get_absolute_url())
        self.assertEqual(draft.merged, first)
        self.assertFalse(draft.approved)
        self.assertFalse(draft.doc["pride"])
        self.assertEqual(draft.doc["cook"], "ORIGINAL COOK")
        self.assertEqual(draft.doc["title"], "VERSION ONE")
        self.assertEqual(self.client.get(merge).status_code, 404)
        retry = self.client.post(merge, data, HTTP_X_ALBUM_SAVE="preview")
        self.assertEqual(retry.json(), response.json())
        self.assertEqual(self.p.book.pages.count(), 2)

    def test_withdrawn_source_cannot_be_adapted_from_open_preview(self):
        self.save()
        self.publish()
        url = f"/fork/{self.p.pk}/"
        review = self.guest.post(url, {"raw": '{"recipe":{"title":"sample"}}', "import": ""})
        self.client.post(self.url + "action/", dict(action="withdraw"))
        self.assertEqual(
            self.guest.post(url, {"preview": review.context["token"]}).status_code, 404
        )
        self.assertEqual(Book.objects.count(), 1)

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
            dict(region=""),
            dict(image=sample_image()),
            dict(country="BAD"),
            dict(image=SimpleUploadedFile("x.jpg", b"bad"), permission="on"),
        ]:
            self.assertEqual(self.client.post("/record/", {**self.form, **bad}).status_code, 200)
        self.assertEqual(Page.objects.count(), 0)
        self.save(
            country="MC",
            region="",
            no_region="on",
            steps="",
            ingredients="",
            cues="",
            conditions="",
        )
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

    def test_pride_hint_is_not_a_default(self):
        example = "我妈包的饺子是全世界得肉率最高的饺子！"
        language = {"HTTP_ACCEPT_LANGUAGE": "zh-CN"}
        manual = self.client.get("/record/?manual=1", **language)
        draft = self.client.post(
            "/record/",
            dict(
                raw=json.dumps({"recipe": {"title": "TEST", "pride": "AI ONLY"}}), **{"import": "1"}
            ),
            **language,
        )
        self.assertNotContains(draft, "AI ONLY")
        self.save(pride="")
        publish = self.client.get(self.url, **language)
        for response in (manual, draft, publish):
            self.assertContains(response, example, count=1)
            self.assertContains(response, 'placeholder="' + example + '"></textarea>')
            self.assertContains(response, "大胆炫耀你的家人！")
            self.assertContains(response, "别谦虚，这里是你家的后援会。")
            self.assertNotContains(response, "请适当放弃谦虚！！！")
        self.assertContains(publish, 'aria-describedby="pride-help" required')
        self.assertNotContains(manual, 'aria-describedby="pride-help" required')
        self.assertNotContains(draft, 'aria-describedby="pride-help" required')
        self.assertFalse(self.p.doc["pride"])
        self.client.post(
            self.url + "action/",
            dict(action="publish", consent="yes", pride="爸，你就是最棒的！！！"),
        )
        self.p.refresh_from_db()
        self.assertEqual(self.p.doc["pride"], "爸，你就是最棒的！！！")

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
        self.assertEqual(self.client.get(edit).context["form"].initial["pride"], "")
        self.client.post(edit, {**self.form, "base": 1, "pride": ""})
        draft = self.p.book.latest
        self.assertEqual(draft.number, 2)
        self.assertEqual(draft.doc["pride"], "")
        self.assertEqual(
            parse(self.client.get(draft.get_absolute_url() + "export/").content)["license"],
            "private",
        )
        for pride in ("", "   ", "x" * 181):
            self.client.post(
                draft.get_absolute_url() + "action/",
                dict(action="publish", consent="on", pride=pride),
            )
            self.assertEqual(self.anon.get(draft.get_absolute_url()).status_code, 404)
        self.client.post(
            draft.get_absolute_url() + "action/",
            dict(action="publish", consent="on", pride="我的原话"),
        )
        self.assertContains(self.anon.get(draft.get_absolute_url()), "我的原话")

    def test_visitor_language_and_version_locked_translation(self):
        from .translations import lines

        self.save(pride="原话", steps="测试标记 123")
        self.publish()
        path = self.url + "languages/"
        bundle = {k: [k.title() + " " + s for s in lines(self.p.doc)] for k in ("it", "en")}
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

    def test_language_replies_merge_and_withdraw_independently(self):
        from .translations import lines

        self.save(pride="原话", steps="标记 12°C")
        self.publish()
        path = self.url + "languages/"

        def submit(raw, **extra):
            response = self.client.post(path, {"reviewed": "on", "bundle": raw, **extra})
            self.p.refresh_from_db()
            return response.status_code

        it, es, fr = ([lang + " " + s for s in lines(self.p.doc)] for lang in ("it", "es", "fr"))
        en = ["EN " + s for s in lines(self.p.doc)]
        self.assertEqual(submit(json.dumps({"it": it})), 200)
        self.assertEqual(self.p.translations, {})
        raw = json.dumps({"es": es, "en": en})
        self.assertEqual(submit(json.dumps({"it": it, "en": en})), 302)
        self.assertEqual(submit("Resultado\n```json\n" + raw + "\n```"), 302)
        self.assertEqual(self.p.translations, {"it": it, "es": es, "en": en})
        for bad in (
            raw + raw,
            raw.replace("12\\u00b0", "15\\u00b0"),
            raw[:-1] + "," + raw[1:],
            json.dumps({"fr": ["\x00" + s for s in fr]}),
        ):
            self.assertEqual(submit(bad), 200)
        self.assertEqual(submit(json.dumps({"fr": fr}), remove="invalid"), 200)
        self.assertEqual(self.p.translations, {"it": it, "es": es, "en": en})
        self.assertEqual(self.client.post(path, {"remove": "it"}).status_code, 302)
        self.p.refresh_from_db()
        self.assertEqual(self.p.translations, {"es": es, "en": en})
        self.assertEqual(self.client.post(path, {"remove": "en"}).status_code, 302)
        for path in ("/", self.home.get_absolute_url(), self.url):
            self.assertContains(self.anon.get(path, HTTP_ACCEPT_LANGUAGE="es-MX"), "es 原话")
            self.assertNotContains(self.anon.get(path, HTTP_ACCEPT_LANGUAGE="it-IT"), "it 原话")

    def test_translation_measurements(self):
        from .translations import numbers

        for value, changed in [
            ("−12°C", "12°C"),
            ("12°C", "12°F"),
            ("12g", "12kg"),
            ("1/2", "1:2"),
            ("½", "¼"),
            ("½ kg", "½ g"),
            ("1½ tsp", "1½ tbsp"),
            ("⅔ ml", "⅔ l"),
            ("−¼ °C", "¼ °C"),
            ("１／２ g", "１：２ g"),
            ("3%", "3"),
            ("2 ml", "2 oz"),
            ("7", "٧"),
        ]:
            self.assertNotEqual(numbers(value), numbers(changed))
        self.assertEqual(numbers("12°C"), numbers("12 °C"))
        self.assertEqual(numbers("½ kg"), numbers("½ kg"))
        self.assertEqual(numbers("⅔ g"), numbers("⅔g"))

    def test_public_schema_matches_files(self):
        from pathlib import Path

        from jsonschema import Draft202012Validator

        from . import intake, practice, protocol

        root = Path(__file__).resolve().parent.parent
        start = self.anon.get("/start/")
        for name, doc in [
            ("schema", protocol.schema),
            ("interview.schema", protocol.intake),
            ("recreation.schema", practice.RECREATION),
        ]:
            path = f"/{name}.json"
            self.assertContains(start, f'href="{path}"')
            response = self.anon.get(path)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json(), doc)
            Draft202012Validator.check_schema(doc)
            self.assertEqual(json.loads((root / "docs" / f"{name}.json").read_text()), doc)

        # Offline skill and both clipboard exports must agree with the live importer.
        for name in ("SKILL.md", "export.txt", "export-zh.txt"):
            text = (root / "static" / name).read_text(encoding="utf-8-sig")
            self.assertEqual(json.loads(text.strip().splitlines()[-1]), protocol.intake)
        for name in (
            "chatgpt-split-draft",
            "gemini-draft",
            "qwen-draft",
            "gemini-coach-zh",
            "gemini-practice-es",
        ):
            with self.subTest(reply=name):
                raw = (root / "kitchen" / "fixtures" / f"{name}.txt").read_text()
                obj = intake.one_object(raw)
                schema = (
                    practice.RECREATION
                    if name in ("gemini-coach-zh", "gemini-practice-es")
                    else protocol.intake
                )
                Draft202012Validator(schema).validate(obj)
                if schema is protocol.intake:
                    self.assertFalse(intake.unpack(raw).get("pride"))
                    obj["recipe"]["pride"] = "NOT FROM THE RECORDER"
                    self.assertFalse(Draft202012Validator(schema).is_valid(obj))
        self.assertFalse(Page.objects.exists())

    def test_publish_without_individual_field_minimums(self):
        for detail in ({}, {"ingredients": ["TEST"]}, {"steps": ["TEST"]}, {"conditions": "TEST"}):
            recipe = dict(
                title="TEST", cook="TEST", country="CN", region="浙江", language="zh", **detail
            )
            preview = self.client.post(
                "/record/", {"import": "", "raw": json.dumps({"recipe": recipe})}
            )
            saved = self.client.post(
                "/record/", {"preview": preview.context["token"], "pride": "TEST"}
            )
            self.client.post(saved.url + "action/", {"action": "publish", "consent": "yes"})
            self.assertEqual(self.anon.get(saved.url).status_code, 200 if detail else 404)

    def test_partial_document_then_complete_file(self):
        reply = 'Here it is.\n```json\n{"format":"mama/1","recipe":{"title":"厨房记忆","cook":"奶奶","story":"来一点儿"}}\n```'
        response = self.client.post("/record/", {"import": "", "raw": reply})
        self.assertContains(response, "来一点儿")
        self.assertNotContains(response, "id_ingredients")
        self.assertFalse(Page.objects.exists())
        token = response.context["token"]
        self.guest.post("/record/", {"preview": token, "pride": "wrong household"})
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
                "region": "浙江省",
                "ingredients": [{"name": "待确认", "amount": "少许"}],
                "steps": ["待示范"],
                "conditions": "未知",
                "cues": "未知",
                "pride": "替写",
            },
        }
        uploaded = SimpleUploadedFile("reply.md", json.dumps(doc).encode("utf-8-sig"))
        response = self.client.post(edit, {"import": "", "document": uploaded})
        self.assertNotContains(response, "我写的这句话")
        self.assertNotContains(response, "替写")
        payload = {"preview": response.context["token"], "pride": "我写的这句话"}
        self.client.post(edit, payload)
        self.assertEqual(self.client.post(edit, payload).status_code, 409)
        self.assertEqual(first.book.pages.count(), 2)
        second = first.book.latest
        self.assertEqual(second.doc["ingredients"][0]["amount"], "少许")
        self.assertEqual(first.doc["story"], "")
        self.assertEqual(first.book.memories.get().text, "来一点儿")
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

    def share_memory(self, item):
        url = item.get_absolute_url() + "change/"
        preview = self.client.post(url, dict(action="preview"))
        self.assertEqual(preview.status_code, 200)
        response = self.client.post(
            url, dict(action="publish", token=preview.context["token"], consent="on")
        )
        self.assertEqual(response.status_code, 302)

    def test_memory_share_is_independent_of_recipe_and_drafts(self):
        self.save(image=sample_image(), permission="on", story="STORY_BODY")
        book = self.p.book
        items = list(book.memories.all())
        self.assertEqual(len(items), 2)
        for item in items:
            link = item.get_absolute_url()
            for response in (
                self.client.get(link),
                self.client.post(link + "change/", dict(action="preview")),
            ):
                self.assertNotContains(response, 'property="og:')
                self.assertNotContains(response, 'class="postcard"')
            self.share_memory(item)
            response = self.anon.get(link + "?read=fr&from=abc", secure=True)
            self.assertContains(response, f'property="og:url" content="https://testserver{link}"')
            self.assertNotContains(response, self.form["title"])
            self.assertNotContains(response, self.url)
        self.publish()
        book.pages.create(number=2, doc={**self.p.doc, "title": "DRAFT_NAME"})
        for item in items:
            link = item.get_absolute_url()
            for client in (self.client, self.anon):
                response = client.get(link + "?from=abc", secure=True)
                self.assertContains(response, f'href="{self.url}"')
                self.assertNotContains(response, "DRAFT_NAME")
                head = response.content.decode().split("</head>")[0]
                self.assertIn(self.form["title"], head)
                self.assertIn(
                    'property="og:image" content="https://testserver/static/share.jpg"', head
                )
                for excluded in ("STORY_BODY", link + "image/", "from=abc", self.form["pride"]):
                    self.assertNotIn(excluded, head)
        book.hidden = True
        book.save(update_fields=["hidden"])
        for item in items:
            link = item.get_absolute_url()
            self.assertEqual(self.anon.get(link).status_code, 404)
            self.assertNotContains(self.client.get(link), 'property="og:')
            self.assertNotContains(self.client.get(link), 'class="postcard"')
        book.hidden = False
        book.save(update_fields=["hidden"])
        self.client.post(self.url + "action/", {"action": "withdraw"})
        for item in items:
            link = item.get_absolute_url()
            response = self.anon.get(link)
            self.assertContains(response, 'property="og:title"')
            self.assertNotContains(response, self.form["title"])
            self.assertNotContains(response, self.url)
            self.client.post(link + "change/", dict(action="hide"))
            self.assertEqual(self.anon.get(link).status_code, 404)
            self.assertNotContains(self.client.get(link), 'property="og:')
            self.assertEqual(self.anon.get(link + "image/").status_code, 404)

    def test_memory_boundaries(self):
        entries = [dict(kind=k, text="SECRET-" + k) for k in ["first", "why", "story", "interview"]]
        self.save()
        original = self.p
        payload = {**original.doc, "memories": entries, "pride": "injected"}
        review = self.client.post(
            "/record/", {"import": "", "raw": json.dumps({"recipe": payload})}
        )
        self.assertContains(review, "SECRET-first")
        self.assertNotContains(review, "injected")
        self.client.post("/record/", {"preview": review.context["token"], "pride": "手写"})
        self.p = Page.objects.last()
        self.url = self.p.get_absolute_url()
        book = self.p.book
        self.assertNotIn("memories", self.p.doc)
        self.assertEqual(book.memories.filter(public=False).count(), 4)
        manage = book.get_absolute_url() + "memories/"
        self.assertEqual(self.guest.get(manage).status_code, 404)
        failed = self.client.post(manage, {"import": "", "raw": '{"recipe":{"title":"SECRET"}}'})
        self.assertIn("recipe.memories missing", failed.context["repair"])
        self.assertNotIn("SECRET", failed.context["repair"])
        self.client.post(manage, dict(photos=[sample_image(), sample_image()], permission="on"))
        pictures = list(book.memories.filter(kind="photo"))
        self.assertEqual(len(pictures), 2)
        first = book.memories.get(kind="first")
        link = first.get_absolute_url()
        for item in book.memories.all():
            self.assertEqual(self.guest.get(item.get_absolute_url()).status_code, 404)
            self.assertEqual(self.anon.get(item.get_absolute_url() + "image/").status_code, 404)
            self.assertEqual(
                self.guest.post(
                    item.get_absolute_url() + "change/", dict(action="preview")
                ).status_code,
                404,
            )
        change = link + "change/"
        self.assertEqual(
            self.client.post(change, dict(action="publish", consent="on")).status_code, 409
        )
        token = self.client.post(change, dict(action="preview")).context["token"]
        self.client.post(change, dict(action="edit", text="FIRST MEMORY"))
        self.assertEqual(
            self.client.post(change, dict(action="publish", consent="on", token=token)).status_code,
            409,
        )
        self.share_memory(first)
        self.assertContains(self.anon.get(link), "FIRST MEMORY")
        self.assertNotContains(self.anon.get(link), "手写")
        self.assertEqual(self.anon.get(self.url).status_code, 404)
        self.publish()
        self.share_memory(pictures[0])
        visible = pictures[0].get_absolute_url() + "image/"
        hidden = pictures[1].get_absolute_url() + "image/"
        self.assertContains(self.anon.get(self.url), "FIRST MEMORY")
        self.assertContains(self.anon.get(self.url), visible)
        self.assertEqual(self.anon.get(visible).status_code, 200)
        self.assertNotIn(b"private-location", self.anon.get(visible).content)
        self.assertEqual(self.anon.get(hidden).status_code, 404)
        for path in [
            "/",
            self.home.get_absolute_url(),
            self.url,
            self.url + "export/",
            self.url + "card/",
            self.home.get_absolute_url() + "honors/",
            f"/fork/{self.p.pk}/",
            self.url + "languages/",
        ]:
            response = (self.client if path.endswith("languages/") else self.guest).get(path)
            self.assertNotContains(response, "SECRET-")
            self.assertNotContains(response, hidden)
            if path != self.url:
                self.assertNotContains(response, "FIRST MEMORY")
        self.client.post(change, dict(action="edit", text="PRIVATE EDIT"))
        self.assertEqual(self.anon.get(link).status_code, 404)
        self.assertNotContains(self.anon.get(self.url), "PRIVATE EDIT")
        self.client.post(self.url + "action/", dict(action="withdraw"))
        self.assertEqual(self.anon.get(visible).status_code, 200)
        self.client.post(pictures[0].get_absolute_url() + "change/", dict(action="hide"))
        self.assertEqual(self.anon.get(visible).status_code, 404)

    def test_no_imported_consent(self):
        for entry in [
            dict(kind="story", text="s", public=True),
            dict(kind="pride", text="s"),
            dict(kind="why", text=" "),
        ]:
            response = self.client.post(
                "/record/",
                {
                    "import": "",
                    "raw": json.dumps({"recipe": {"title": "TEST", "memories": [entry]}}),
                },
            )
            self.assertNotIn("token", response.context)
        self.assertFalse(Page.objects.exists())

    def test_album_import_does_not_replace_recipe(self):
        self.save()
        self.publish()
        original = self.p.doc
        url = self.p.book.get_absolute_url() + "memories/"
        raw = json.dumps(
            {
                "format": "mama/1",
                "recipe": {
                    "title": "REPLACE",
                    "pride": "AI",
                    "memories": [{"kind": "interview", "text": "TEST SECRET"}],
                },
            }
        )
        for _ in range(2):
            self.assertRedirects(self.client.post(url, dict(raw=raw, **{"import": ""})), url)
        self.p.refresh_from_db()
        self.assertEqual(self.p.doc, original)
        self.assertEqual(self.p.book.pages.count(), 1)
        self.assertFalse(self.p.book.memories.get().public)
        self.assertContains(self.client.get(url), "TEST SECRET")
        self.assertNotContains(self.anon.get(self.url), "TEST SECRET")
        self.assertEqual(self.guest.post(url, dict(raw=raw, **{"import": ""})).status_code, 404)

    def test_previous_stories_are_quarantined(self):
        from importlib import import_module

        from django.apps import apps

        from .translations import lines

        self.save()
        self.publish()
        before = lines(self.p.doc)
        self.p.doc["story"] = "MIGRATION SECRET"
        before.insert(2, "MIGRATION SECRET")
        self.p.translations = {"it": ["it " + text for text in before]}
        self.p.save()
        import_module("kitchen.migrations.0006_family_memories").separate(apps, None)
        self.p.refresh_from_db()
        self.assertEqual(self.p.translations["it"], ["it " + text for text in lines(self.p.doc)])
        self.assertFalse(self.p.book.memories.get().public)
        self.assertNotContains(self.anon.get(self.url + "export/"), "MIGRATION SECRET")

    def test_follow_up_limits_and_changes(self):
        self.save(story="SECRET MOMENT", unknown="CHECK LABEL", pride="MY WORDS")
        path = self.p.book.get_absolute_url() + "edit/"
        r = self.client.get(path, HTTP_ACCEPT_LANGUAGE="zh-CN")
        prompt = r.context["follow_prompt"]
        self.assertIn("CHECK LABEL", prompt)
        self.assertIn("少许", prompt)
        self.assertNotIn("MY WORDS", prompt)
        self.assertNotIn("SECRET MOMENT", prompt)
        self.assertNotIn("private-login", prompt)
        self.assertEqual(self.guest.get(path).status_code, 404)
        updated = {
            **self.p.doc,
            "steps": ["TEST changed"],
            "ingredients": [],
            "storage": "TEST new",
        }
        review = self.client.post(
            path,
            {"raw": json.dumps({"recipe": updated}), "import": ""},
            HTTP_ACCEPT_LANGUAGE="zh-CN",
        )
        self.assertContains(review, "新版没写")
        self.assertContains(review, "TEST changed")
        self.assertContains(review, "TEST new")
        self.assertContains(review, "待家人示范")
        self.assertNotContains(review, "MY WORDS")
        self.assertNotContains(review, "SECRET MOMENT")
        self.assertEqual(self.p.book.pages.count(), 1)

    def test_recheck_partial_revision_without_sending_family_data(self):
        from copy import deepcopy
        from pathlib import Path

        before = json.loads((Path(__file__).parent / "fixtures/chatgpt-measures.txt").read_text())[
            "recipe"
        ]
        before["story"] = "SECRET STORY"
        first = self.client.post("/record/", {"import": "", "raw": json.dumps({"recipe": before})})
        self.client.post("/record/", {"preview": first.context["token"], "pride": "SECRET PRIDE"})
        page = Page.objects.get()
        path = page.book.get_absolute_url() + "edit/"

        def review(doc):
            return self.client.post(
                path,
                {"import": "", "raw": json.dumps({"recipe": doc})},
                HTTP_ACCEPT_LANGUAGE="zh-CN",
            )

        changed = deepcopy(before)
        changed["ingredients"][0] = {"name": "米饭", "amount": "1", "unit": "碗"}
        changed["steps"].pop()
        response = review(changed)
        self.assertContains(response, 'data-copy-prompt="repair-text"')
        prompt = response.context["repair"]
        for key in ("recipe.ingredients", "recipe.steps", "mama/1"):
            self.assertIn(key, prompt)
        for text in ("小碗拌饭", "测试阿姨", "花碗", "SECRET STORY", "SECRET PRIDE", "熟玉米粒"):
            self.assertNotIn(text, prompt)
        for key in ("amount", "unit", "basis", "original"):
            doc = deepcopy(before)
            row = doc["ingredients"][1]
            if key in ("amount", "unit"):
                row[key] = ""
                row.pop("basis")
                row.pop("original")
            elif key == "basis":
                row.pop(key)
                row.pop("original")
            else:
                row.pop(key)
            self.assertContains(review(doc), 'data-copy-prompt="repair-text"')
        clean = deepcopy(before)
        clean["ingredients"].reverse()
        clean["steps"].append("TEST EXTRA")
        self.assertNotContains(review(clean), 'data-copy-prompt="repair-text"')
        clean["ingredients"].pop()
        self.assertContains(review(clean), 'data-copy-prompt="repair-text"')
        self.assertEqual(Page.objects.count(), 1)
        self.assertEqual(page.doc["ingredients"], before["ingredients"])

    def test_recheck_changed_measures_not_just_missing_fields(self):
        from copy import deepcopy

        from . import intake

        corn = dict(
            name="TEST CORN", amount="18", unit="g", original="TEST HANDFUL", basis="measured"
        )
        before = dict(
            ingredients=[corn, {**corn, "original": "TEST SPOON", "amount": "12"}],
            steps=["A ½ kg", "B 3 min"],
            conditions="TEST 80 mL",
            yield_text="2人",
            unknown="CHECK 1",
        )

        def check(after, path):
            result = intake.recheck(before, after, "EXPORT")
            self.assertIn("recipe." + path, result["repair"])
            self.assertNotIn("TEST CORN", result["repair"])
            self.assertNotIn("TEST HANDFUL", result["repair"])
            self.assertNotIn("80 mL", result["repair"])

        for key, value in (
            ("unit", "kg"),
            ("amount", "180"),
            ("basis", "estimated"),
            ("original", "TEST OTHER"),
        ):
            with self.subTest(key=key):
                changed = deepcopy(before)
                changed["ingredients"][0][key] = value
                check(changed, "ingredients")
        swapped = deepcopy(before)
        swapped["ingredients"][0]["amount"] = "12"
        swapped["ingredients"][1]["amount"] = "18"
        check(swapped, "ingredients")
        for key, value in (
            ("steps", ["A ½ g", "B 3 min"]),
            ("steps", ["B 3 min", "A ½ kg"]),
            ("conditions", "TEST 80 L"),
            ("steps", ["A ½ kg", "B 3 hours"]),
            ("yield_text", "20人"),
        ):
            check({**before, key: value}, key)
        self.assertIn(
            "recipe.steps",
            intake.recheck({"steps": ["测试 5 分钟"]}, {"steps": ["测试 5 小时"]}, "EXPORT")["repair"],
        )
        additions = dict(
            ingredients=[*reversed(before["ingredients"]), dict(name="NEW")],
            steps=["NEW 1", "A ½kg", "B 3 min"],
            conditions="TEST 80 mL AND 100 mL",
            yield_text="2人",
            unknown="CHECK",
        )
        self.assertEqual(intake.recheck(before, additions, "EXPORT"), {})
        unmeasured = {"ingredients": [dict(name="TEST CORN", original="TEST HANDFUL")]}
        self.assertEqual(intake.recheck(unmeasured, before, "EXPORT"), {})

    def test_interview_measurement_revisions(self):
        from pathlib import Path

        for model in ("chatgpt", "gemini"):
            first = None
            for suffix in ("", "-update"):
                raw = (
                    Path(__file__).parent / "fixtures" / f"{model}-measures{suffix}.txt"
                ).read_text()
                path = first.book.get_absolute_url() + "edit/" if first else "/record/"
                review = self.client.post(path, {"raw": raw, "import": ""})
                self.assertContains(review, 'id="id_pride"')
                self.assertFalse(review.context["doc"].get("pride"))
                saved = self.client.post(
                    path, {"preview": review.context["token"], "pride": "TEST ONLY"}
                )
                self.p = Page.objects.latest("pk")
                self.url = self.p.get_absolute_url()
                self.assertEqual(saved.url, self.url)
                if first:
                    self.assertEqual(self.p.book_id, first.book_id)
                    self.assertEqual(self.p.number, 2)
                    self.assertNotContains(self.anon.get(first.book.get_absolute_url()), "90 mL")
                else:
                    first = self.p
                self.publish()
                recipe = self.anon.get(self.url + "export/").json()["recipe"]
                self.assertEqual(recipe["ingredients"], json.loads(raw)["recipe"]["ingredients"])
            old = self.anon.get(first.get_absolute_url() + "export/").json()["recipe"]
            self.assertEqual(old["ingredients"], recipe["ingredients"][:3])
            self.assertNotIn("90 mL", old["conditions"])
            self.assertContains(self.anon.get(first.book.get_absolute_url()), "90 mL")

    def test_two_standalone_prompts(self):
        from . import protocol

        for locale in ("zh-CN", "en"):
            for client, url in ((Client(), "/start/"), (self.client, "/record/")):
                response = client.get(url, HTTP_ACCEPT_LANGUAGE=locale)
                interview = response.context["prompt"]
                export = response.context["export_prompt"]
                self.assertNotIn("JSON", interview)
                self.assertNotIn("recipe.memories", interview)
                self.assertIn("pride" if locale == "en" else "骄傲宣言", interview)
                self.assertIn("pride", export)
                self.assertIn(
                    "中间不用逗号" if locale == "zh-CN" else "without an internal comma", export
                )
                for prompt in (interview, export):
                    self.assertIn("玩笑" if locale == "zh-CN" else "jokes", prompt)
                    self.assertIn("不固定" if locale == "zh-CN" else "variable", prompt)
                    self.assertIn("polish" if locale == "en" else "润色", prompt)
                self.assertEqual(json.loads(export.splitlines()[-1]), protocol.intake)
                self.assertNotIn("pride", protocol.intake["properties"]["recipe"]["properties"])
                self.assertContains(response, 'id="export-copy"')

    def test_specific_safe_corrections(self):
        guest = Client()
        for raw, detail in [
            ('{"recipe":{"title":"SECRET"', "column"),
            ('{"recipe":{"title":"SECRET","title":"B"}}', "Duplicate"),
            ('{"recipe":{"SECRET":1}}', "unsupported"),
            (
                '{"recipe":{"ingredients":[{"name":"SECRET","amount":2}]}}',
                "recipe.ingredients[0].amount",
            ),
            ('{"recipe":{"ingredients":[{"name":"SECRET|1"}]}}', "no |"),
            (
                '{"recipe":{"memories":[{"kind":"SECRET","text":"SECRET"}]}}',
                "recipe.memories[0].kind",
            ),
            ('{"recipe":{"title":"SECRET","region":"SECRET","no_region":true}}', "conflicts"),
            ('{"recipe":{"title":"SECRET","country":"ZZ"}}', "ISO"),
            ('{"recipe":{"steps":["SECRET\\nB"]}}', "recipe.steps[0]"),
        ]:
            for client, url in ((guest, "/start/"), (self.client, "/record/")):
                with self.subTest(detail=detail, url=url):
                    response = client.post(
                        url, {"raw": raw, "import": ""}, HTTP_ACCEPT_LANGUAGE="en"
                    )
                    repair = response.context["repair"]
                    self.assertIn(detail, repair.splitlines()[1])
                    self.assertTrue(repair.endswith(response.context["export_prompt"]))
                    self.assertNotIn("SECRET", repair)

    def test_repair_does_not_relay_data(self):
        for raw in (
            '{"recipe":{"title":"SECRET DRAFT"',
            '{"recipe":{"country":"SECRET DRAFT","title":"TEST"}}',
        ):
            response = self.client.post("/record/", {"raw": raw, "import": ""})
            self.assertIn("mama/1", response.context["repair"])
            self.assertNotIn("SECRET DRAFT", response.context["repair"])
        for case in [
            {},
            {"document": SimpleUploadedFile("draft.txt", b"X" * 500001)},
            {"raw": "same", "document": SimpleUploadedFile("draft.txt", b"same")},
        ]:
            r = self.client.post("/record/", {**case, "import": ""})
            self.assertNotIn("repair", r.context)
        self.assertFalse(Page.objects.exists())

    def test_highlights_are_signed_opt_in_and_extractive(self):
        from . import intake, protocol

        steps = ["轻轻抖开", "留下两侧的褶子", "对折"]
        doc = dict(title="试样", steps=steps, highlights=steps, pride="AI", unknown="假的")

        def draft():
            return json.dumps(dict(format="mama/1", recipe=doc))

        preview = self.client.post("/record/", dict(raw=draft(), **{"import": ""}))
        self.assertContains(preview, 'name="confirmed_highlights"', count=3)
        token = preview.context["token"]
        self.assertEqual(
            self.client.post(
                "/record/", dict(preview=token, confirmed_highlights="fake")
            ).status_code,
            400,
        )
        self.client.post("/record/", dict(preview=token, confirmed_highlights=["0", "2"]))
        saved = Page.objects.get().doc
        self.assertEqual(saved["highlights"], [steps[0], steps[2]])
        self.assertFalse(saved["pride"])
        for fake in ("假的", "AI", "抖开", "对折3次"):
            doc["highlights"] = [fake]
            with self.assertRaises(protocol.FieldError):
                intake.unpack(draft())
        doc["highlights"] = steps
        preview = self.client.post("/record/", dict(raw=draft(), **{"import": ""}))
        self.client.post("/record/", dict(preview=preview.context["token"]))
        self.assertNotIn("highlights", Page.objects.latest("pk").doc)
