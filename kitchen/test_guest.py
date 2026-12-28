import json
import re
import time
from pathlib import Path
from unittest.mock import patch

from django.core import mail
from django.core.cache import cache
from django.test import Client, TestCase, override_settings

from .models import Family, Memory, Page


def signup_code_from_mail(email):
    message = mail.outbox[-1]
    assert [recipient.lower() for recipient in message.to] == [email.lower()]
    return re.search(r"(?<!\d)\d{6}(?!\d)", message.body).group()


def request_signup_code(client, email):
    response = client.post("/signup/code/", {"username": email})
    assert response.status_code == 200
    return signup_code_from_mail(email)


@override_settings(LEGACY_GUEST_PREVIEW=True)
class GuestPreview(TestCase):
    def setUp(self):
        cache.clear()
        self.raw = (Path(__file__).parent / "fixtures/chatgpt-draft.txt").read_text()

    def signup_entry(self, token):
        email = "sample@example.com"
        return dict(
            guest_token=token,
            code=request_signup_code(self.client, email),
            enter="signup",
            username=email,
            nickname="小汤圆",
            family="Home",
            authority="on",
            country="CN",
            password1="sample-N7g91_aHp!",
            password2="sample-N7g91_aHp!",
        )

    def test_interview_return_has_no_private_context(self):
        from django.contrib.auth.models import User

        with self.settings(ALLOWED_HOSTS=["example.org"]):
            options = dict(secure=True, HTTP_HOST="example.org")

            def check(client, path):
                context = client.get(path + "?invitation=SECRET", **options).context
                link = "https://example.org/start/#export-copy"
                self.assertEqual(context["prompt"].splitlines()[-1], link)
                self.assertIn("Not saved yet", context["prompt"])
                self.assertIn("plain text code block", context["prompt"])
                chinese = client.get(path, HTTP_ACCEPT_LANGUAGE="zh-CN", **options).context[
                    "prompt"
                ]
                self.assertIn("收到第二段指令后再整理", chinese)
                self.assertNotIn(link, chinese)
                self.assertNotIn("SECRET", chinese)
                self.assertNotIn("SECRET", context["prompt"])
                self.assertNotIn(link, context["export_prompt"])
                self.assertNotIn("$schema", context["prompt"])

            check(self.client, "/start/")
            family = Family.objects.create(
                name="SECRET KITCHEN", manager=User.objects.create_user("test-user")
            )
            self.client.force_login(family.manager)
            check(self.client, "/record/")
            response = self.client.post("/start/", dict(raw=self.raw, **{"import": ""}), **options)
            self.assertContains(response, "团圆汤")
            self.assertContains(response, 'id="id_pride"')
            self.assertFalse(Page.objects.exists())
            self.assertEqual(
                self.client.post(
                    "/record/", dict(preview=response.context["token"]), **options
                ).status_code,
                302,
            )
            page = Page.objects.get()
            self.assertEqual(page.book.family, family)
            self.assertFalse(page.book.public)
            update = self.client.get(page.book.get_absolute_url() + "edit/", **options)
            self.assertNotIn("example.org", update.context["follow_prompt"])
            self.assertNotIn("example.org", update.context["prompt"])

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
                self.assertCountEqual(preview.context["gaps"], ["与我的关系", "骄傲宣言"])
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
                    self.assertFalse(any(i.get("basis") == "estimated" for i in doc["ingredients"]))
        self.assertFalse(Page.objects.exists())
        self.assertFalse(Family.objects.exists())

    def test_device_copy_is_only_a_reimportable_interview(self):
        from . import intake, protocol

        for name in ("chatgpt-draft", "gemini-draft", "chatgpt-measures-update"):
            raw = (Path(__file__).parent / "fixtures" / (name + ".txt")).read_text()
            original = intake.unpack(raw)
            preview = self.client.post("/start/", dict(raw=raw))
            file = preview.context["device_copy"]
            packet = protocol.parse(file, interview=True)
            self.assertNotIn("pride", packet["recipe"])
            self.assertNotIn(preview.context["token"], file)
            self.assertEqual(intake.unpack(file), original)
            self.assertLessEqual(len(file.encode()), intake.MAX_BYTES)
            with patch("django.core.signing.time.time", return_value=time.time() + 86400):
                later = Client().post("/start/", dict(raw=file))
            self.assertEqual(later.context["doc"], original)
            self.assertNotEqual(later.context["token"], preview.context["token"])
        self.assertFalse(Family.objects.exists())
        self.assertFalse(Page.objects.exists())
        self.assertFalse(Memory.objects.exists())

    def test_compact_reply_can_still_be_kept_if_normalization_exceeds_limit(self):
        from . import intake

        raw = '{"recipe":{"ingredients":["TEST"]}}'
        with patch.object(intake, "MAX_BYTES", len(raw)):
            preview = self.client.post("/start/", dict(raw=raw))
            self.assertContains(preview, "TEST")
            self.assertNotContains(preview, 'id="device-copy"')
            self.assertContains(preview, 'id="guest-access"')

    def test_private_until_confirmed(self):
        draft = json.loads(self.raw)
        draft["recipe"]["pride"] = "FORGED"
        preview = self.client.post("/start/", dict(raw=json.dumps(draft)))
        self.assertNotContains(preview, "FORGED")
        self.assertContains(preview, "团圆汤")
        self.assertIn("no-store", preview["Cache-Control"])
        self.assertNotIn("团圆汤", str(dict(self.client.session)))
        self.assertFalse(Family.objects.exists())
        entry = self.signup_entry(preview.context["token"])
        retry = self.client.post("/start/keep/", {**entry, "password2": "oops"})
        self.assertContains(retry, "团圆汤")
        self.assertEqual(retry.context["device_copy"], preview.context["device_copy"])
        self.assertNotIn(entry["password1"], retry.context["device_copy"])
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

    def test_login_after_preview_requires_same_session_and_explicit_review(self):
        from django.contrib.auth.models import User

        path = "/start/keep/"
        user = User.objects.create_user("already")
        family = Family.objects.create(manager=user, name="TEST ALBUM")
        token = self.client.post("/start/", dict(raw=self.raw)).context["token"]
        self.assertFalse(self.client.get(path).json())
        self.client.force_login(user)
        entry = dict(guest_token=token, enter="continue", album=str(family.pk))
        status = self.client.get(path)
        self.assertIn("no-store", status["Cache-Control"])
        self.assertEqual(status.json(), {"album": family.pk, "name": family.name})
        isolated = Client()
        isolated.force_login(user)
        self.assertFalse(isolated.get(path).json())
        self.assertRedirects(isolated.post(path, entry), "/start/")
        for invalid in ({"album": "0"}, {"enter": "signup"}, {"guest_token": token + "!"}):
            self.assertRedirects(self.client.post(path, {**entry, **invalid}), "/start/")
        with patch("django.core.signing.time.time", return_value=time.time() + 1802):
            self.assertRedirects(self.client.post(path, entry), "/start/")
        review = self.client.post(path, entry)
        self.assertEqual(review.wsgi_request.user.family, family)
        self.assertNotContains(review, "TEST ALBUM")
        self.assertContains(review, "团圆汤")
        self.assertFalse(self.client.get(path).json())
        self.assertRedirects(self.client.post(path, entry), "/start/")
        self.assertFalse(Page.objects.exists())
        self.assertFalse(Memory.objects.exists())

    def test_preview_tabs_are_independent_and_single_use(self):
        path = "/start/keep/"

        def preview(title):
            raw = json.dumps({"recipe": {"title": title, "language": "zh"}})
            return self.client.post("/start/", dict(raw=raw)).context["token"]

        first = preview("FIRST_DISH")
        second = preview("SECOND_DISH")
        third = preview("SECOND_DISH")
        self.assertNotEqual(second, third)
        self.assertNotIn("SECOND_DISH", str(dict(self.client.session)))
        review = self.client.post(path, self.signup_entry(first))
        self.assertEqual(review.context["doc"]["title"], "FIRST_DISH")
        family = Family.objects.get()
        entry = dict(enter="continue", album=str(family.pk))
        self.assertRedirects(self.client.post(path, dict(entry, guest_token=first)), "/start/")
        for token in (third, second):
            self.assertEqual(self.client.get(path).json(), {"album": family.pk, "name": "Home"})
            payload = dict(entry, guest_token=token)
            self.assertRedirects(self.client.post(path, {**payload, "album": "0"}), "/start/")
            review = self.client.post(path, payload)
            self.assertEqual(review.context["doc"]["title"], "SECOND_DISH")
            self.assertRedirects(self.client.post(path, payload), "/start/")
        self.assertFalse(self.client.get(path).json())
        self.assertNotIn("guest_preview", self.client.session)
        self.assertFalse(Page.objects.exists())

    def test_new_preview_does_not_extend_an_older_one(self):
        first = self.client.post("/start/", dict(raw=self.raw)).context["token"]
        now = time.time()
        with patch("time.time", return_value=now + 900):
            second = self.client.post("/start/", dict(raw=self.raw)).context["token"]
        with patch("time.time", return_value=now + 1802):
            path = "/start/keep/"
            entry = self.signup_entry(first)
            self.assertRedirects(self.client.post(path, entry), "/start/")
            self.assertContains(self.client.post(path, dict(entry, guest_token=second)), "团圆汤")
            self.assertNotIn("guest_preview", self.client.session)

    def test_upgrade_then_logout_clears_remaining_previews(self):
        first = self.client.post("/start/", dict(raw=self.raw)).context["token"]
        session = self.client.session
        session["guest_preview"] = next(iter(session["guest_preview"]))
        session.save()
        second = self.client.post("/start/", dict(raw=self.raw)).context["token"]
        path = "/start/keep/"
        self.assertContains(self.client.post(path, self.signup_entry(first)), "团圆汤")
        album = Family.objects.get()
        self.assertEqual(self.client.get(path).json()["album"], album.pk)
        self.client.post("/logout/")
        self.client.force_login(album.manager)
        self.assertFalse(self.client.get(path).json())
        entry = dict(guest_token=second, enter="continue", album=str(album.pk))
        self.assertRedirects(self.client.post(path, entry), "/start/")
        self.assertFalse(Page.objects.exists())

    def test_expiry_and_binding(self):
        self.assertEqual(
            Client(enforce_csrf_checks=True).post("/start/", {"raw": self.raw}).status_code, 403
        )
        token = self.client.post("/start/", dict(raw=self.raw)).context["token"]
        entry = self.signup_entry(token)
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


@override_settings(LEGACY_GUEST_PREVIEW=True)
class InterviewLanguages(TestCase):
    def test_optional_media_uses_the_site_controls(self):
        from .locales import LANGUAGES, READING

        for code, _ in LANGUAGES:
            with self.subTest(code=code):
                response = self.client.get("/start/", HTTP_ACCEPT_LANGUAGE=code)
                prompt = response.context["prompt"]
                if code == "zh-hans":
                    self.assertNotIn("每一步拍张照片", prompt)
                    self.assertIn("可以建议我拍下来", prompt)
                    self.assertNotIn("管理记忆", prompt)
                    self.assertIn("根据实际能识别的照片、视频和录音交流", prompt)
                    self.assertIn("保留家人的原话和真实做法", prompt)
                    labels = ()
                else:
                    self.assertIn("The website doesn’t take video", prompt)
                    labels = [
                        READING[key].get(code, key)
                        for key in (
                            "Step photo",
                            "Measurement photo",
                        )
                    ]
                for label in labels:
                    self.assertIn(f"“{label}”", prompt)
                combined = prompt + response.context["export_prompt"]
                self.assertNotRegex(
                    combined,
                    r"(?i)确认后|确认文字|先问过家人|ask for permission|agreed to being recorded|confirmed|ask me to paste",
                )
                self.assertNotIn("$schema", prompt)

    def test_interface_language_is_not_recipe_evidence(self):
        from .locales import LANGUAGES, READING

        cache.clear()
        for code, name in LANGUAGES[2:]:
            with self.subTest(code=code):
                client = Client(HTTP_ACCEPT_LANGUAGE=code)
                start = client.get("/start/")
                prompt = start.context["prompt"]
                self.assertIn(name.casefold(), prompt.splitlines()[0].casefold())
                self.assertIn(READING["Organize recipe"][code], prompt)
                self.assertNotIn("“Organize recipe”", prompt)
                self.assertNotIn("$schema", prompt)
                self.assertIn("Never suggest, complete, polish or write my line of pride", prompt)
                self.assertIn("which family dish I want to record today", prompt)
                export = start.context["export_prompt"]
                self.assertIn("$schema", export)
                self.assertIn("Preserve original language", export)
                self.assertIn("Do not translate the recipe", export.splitlines()[0])
                error = client.post("/start/", {"raw": "PRIVATE_TRIAL_BAD_FORMAT"})
                self.assertIn(export, error.context["repair"])
                self.assertNotIn("PRIVATE_TRIAL_BAD_FORMAT", error.context["repair"])
                raw = json.dumps({"recipe": {"title": "测试菜", "language": "zh"}})
                preview = client.post("/start/", {"raw": raw})
                self.assertEqual(preview.context["doc"]["language"], "zh")
                self.assertNotContains(preview, "Private preview · not saved yet")
                self.assertNotContains(preview, "Family location is public")
        self.assertFalse(Page.objects.exists())

    def test_gemini_corrected_measurement(self):
        # Synthetic Gemini replies before and after clarifying the export instruction.
        replies = [
            '{"format":"mama/1","recipe":{"title":"小花碗","language":"zh","ingredients":[{"name":"米饭","amount":"","unit":"","original":"奶奶平时吃饭的碗满满一碗，没有称重"}],"steps":["奶奶把米饭盛进花碗"],"conditions":"花碗；奶奶平时吃饭的碗"}}',
            '{"format":"mama/1","recipe":{"title":"小花碗","language":"zh","relation":"奶奶","ingredients":[{"name":"米饭","amount":"","unit":"","original":"奶奶平时吃饭的碗满满一碗"}],"steps":["奶奶把米饭盛进花碗"],"conditions":"花碗；奶奶平时吃饭的碗"}}',
        ]
        for raw in replies:
            preview = self.client.post("/start/", {"raw": raw}, HTTP_ACCEPT_LANGUAGE="ja")
            recipe = json.loads(raw)["recipe"]
            doc = preview.context["doc"]
            self.assertEqual(doc["ingredients"], recipe["ingredients"])
            self.assertContains(preview, recipe["ingredients"][0]["original"])
            self.assertEqual(doc.get("relation", ""), recipe.get("relation", ""))
            self.assertFalse(doc["cook"])
        self.assertFalse(Page.objects.exists())

    def test_gemini_japanese_chat_chinese_record(self):
        raw = (Path(__file__).parent / "fixtures/gemini-ja-zh.txt").read_text()
        preview = self.client.post("/start/", {"raw": raw}, HTTP_ACCEPT_LANGUAGE="ja")
        doc = preview.context["doc"]
        self.assertEqual((doc["title"], doc["cook"], doc["language"]), ("拌黄瓜", "外婆", "zh"))
        self.assertEqual(doc["ingredients"], json.loads(raw)["recipe"]["ingredients"])
        for key in ("region", "country", "steps", "pride"):
            self.assertFalse(doc[key])
        self.assertContains(preview, "两根手指捏一撮")
        self.assertContains(preview, "確認して編集")
        self.assertNotContains(preview, "自分だけのプレビュー")
        self.assertFalse(Page.objects.exists())


class FamilyInvitations(TestCase):
    def test_local_examples_and_matching_language_only(self):
        from .invitations import DISHES, LINES, invitation
        from .locales import LANGUAGES

        self.assertEqual(set(LINES), {code for code, _ in LANGUAGES})
        for language in LINES:
            self.assertEqual(len(set(invitation(language, "")["dishes"])), 3)
        for region in DISHES.keys() - LINES.keys():
            language = region.split("-")[0]
            if language == "zh":
                language = "zh-hans"
            self.assertEqual(invitation(language, region)["dishes"], DISHES[region])
        self.assertEqual(invitation("es", "en-US, es-MX;q=0")["dishes"], DISHES["es"])
        self.assertEqual(invitation("pt", "es-MX, pt-BR;q=0.8")["dishes"], DISHES["pt-br"])
        for url in ("/", "/spring/"):
            for dish in DISHES["es-mx"]:
                with patch(
                    "django.template.defaultfilters.random_module.choice", return_value=dish
                ):
                    response = self.client.get(url, HTTP_ACCEPT_LANGUAGE="es-MX")
                self.assertContains(response, f"<strong>{dish}</strong>", count=1)
                for other in set(DISHES["es-mx"]) - {dish}:
                    self.assertNotContains(response, other)


class AccountFirst(TestCase):
    def test_require_account_before_recording(self):
        for path, mode in [
            ("/start/?invitation=PRIVATE", ""),
            ("/start/?blank=1", "?blank=1"),
            ("/start/?import=1", "?import=1"),
            ("/record/", ""),
        ]:
            response = self.client.get(path, follow=True)
            self.assertEqual(response.request["PATH_INFO"], "/login/")
            self.assertEqual(response.context["next"], "/record/" + mode)
            self.assertNotContains(response, "PRIVATE")
            self.assertNotContains(response, 'id="raw"')
        response = self.client.post("/start/", {"raw": '{"recipe":{"title":"PRIVATE"}}'})
        self.assertEqual(response.status_code, 302)
        self.assertNotIn("guest_preview", self.client.session)
        self.assertFalse(Page.objects.exists())

    def test_guest_entry_and_browse(self):
        def visit(path):
            return self.client.get(path, HTTP_ACCEPT_LANGUAGE="zh-CN")

        home = visit("/")
        self.assertContains(home, "我在采访您！")
        self.assertNotContains(home, "春节回家，采访一下妈妈")
        self.assertContains(home, 'href="/start/"', count=1)
        for page in (home, visit("/about/"), visit("/spring/")):
            self.assertNotContains(page, "采访指南")
            self.assertNotContains(page, "站在灶台旁，问这几句")
        login = visit("/login/?next=/record/")
        self.assertContains(login, 'href="/signup/?next=%2Frecord%2F"')
        self.assertContains(login, 'class="browse-back" href="/search/"')
        self.assertNotContains(login, "先存进自家相册")
        empty = visit("/search/")
        self.assertContains(empty, "还没有公开的菜谱")
        self.assertNotContains(empty, 'id="explore"')
        self.assertNotContains(empty, 'name="random"')
        self.assertContains(visit("/search/?q=rice"), 'id="explore"')
        self.assertContains(visit("/search/?q=rice"), "没找到，换个词试试？")
