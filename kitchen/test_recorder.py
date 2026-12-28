from django.contrib.auth.models import User
from django.test import Client, TestCase

from .models import Family


class RecorderProfile(TestCase):
    def setUp(self):
        self.family = Family.objects.create(manager=User.objects.create_user("old"), name="Home")
        self.client.force_login(self.family.manager)
        self.client.defaults["HTTP_ACCEPT_LANGUAGE"] = "zh-CN"

    def test_existing_manager_can_add_and_clear_optional_details(self):
        url = "/mine/recorder/"
        previous = self.client.get("/record/").context["prompt"]
        settings = self.client.get("/mine/settings/")
        self.assertTrue(settings.context["recorder_form"]["nickname"].value())
        self.family.refresh_from_db()
        self.assertEqual(self.family.nickname, "")
        self.assertNotIn("性别", previous)
        data = dict(nickname="小雨", gender="female", birth_decade="1990")
        self.assertEqual(self.client.post(url, data).status_code, 302)
        self.family.refresh_from_db()
        for key, value in data.items():
            self.assertEqual(getattr(self.family, key), value)
        for path in ("/record/", "/start/"):
            context = self.client.get(path).context
            for part in ("小雨", "性别为女", "90 后"):
                self.assertIn(part, context["prompt"])
                self.assertNotIn(part, context["export_prompt"])
        self.assertEqual(self.client.post(url, {"nickname": "米粒"}).status_code, 302)
        prompt = self.client.get("/record/").context["prompt"]
        self.assertIn("米粒", prompt)
        for part in ("小雨", "性别", "出生年代", "不愿透露", "90 后"):
            self.assertNotIn(part, prompt)
        self.assertTrue(prompt.endswith(previous))

    def test_invalid_profile_and_public_credit(self):
        for invalid in ({"nickname": " "}, {"gender": "unknown"}, {"birth_decade": "1997"}):
            response = self.client.post("/mine/recorder/", {"nickname": "米粒", **invalid})
            self.assertTrue(response.context["recorder_form"].errors)
        self.family.refresh_from_db()
        self.assertFalse(self.family.nickname)
        self.client.post(
            "/mine/recorder/", dict(nickname="米粒", gender="female", birth_decade="1980")
        )
        book = self.family.books.create(public=True)
        page = book.pages.create(
            approved=True,
            number=1,
            doc=dict(
                title="Rice",
                cook="Dad",
                language="en",
                ingredients=[],
                steps=[],
                country="CN",
                region="上海",
                pride="Rice",
            ),
        )
        visitor = Client()
        for url in (self.family.get_absolute_url(), page.get_absolute_url()):
            response = visitor.get(url)
            self.assertContains(response, "米粒")
            self.assertNotContains(response, "Female")
            self.assertNotContains(response, "1980")
