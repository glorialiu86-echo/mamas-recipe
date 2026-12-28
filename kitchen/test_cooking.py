import json
import re

from django.test import TestCase

from . import practice, tests, translations
from .models import TERMS_VERSION, Confirmation, Note
from .test_guest import request_signup_code


class PublicCooking(TestCase):
    save = tests.Journey.save
    publish = tests.Journey.publish
    share_memory = tests.Journey.share_memory

    def setUp(self):
        tests.Journey.setUp(self)

    def test_personal_request_keeps_original_when_reading_a_family_translation(self):
        self.save()
        self.assertNotContains(self.client.get(self.url), 'id="full-request"')
        self.publish()
        d = self.p.doc
        d["pride"] = "原话 </textarea> & ！"
        d["ingredients"] = [
            dict(name="样本", original="一撮", amount="10", unit="g", basis="estimated")
        ]
        self.p.translations = {"fr": ["FR " + line for line in translations.lines(d)]}
        self.p.save(update_fields=["doc", "translations"])
        response = self.anon.get(self.url + "?read=fr", HTTP_ACCEPT_LANGUAGE="es-MX")
        self.assertTrue(response.context["p"].localized)
        self.assertContains(response, "原话 &lt;/textarea&gt; &amp; ！")
        prompt = response.context["translation_request"]
        self.assertIn("from zh into es", prompt)
        self.assertNotIn("FR ", prompt)
        recipe = json.loads(prompt.splitlines()[-1])
        self.assertEqual(recipe["pride"], d["pride"])
        self.assertEqual(recipe["ingredients"], d["ingredients"])
        self.assertFalse(
            {"cook", "family", "credits", "city", "relation", "source"} & recipe.keys()
        )
        same = self.anon.get(self.url, HTTP_ACCEPT_LANGUAGE="zh-CN")
        self.assertIn("First ask which language", same.context["translation_request"])

    def test_guide_and_markup_are_versioned_public_only(self):
        self.save(
            story="PRIVATE-STORY",
            steps="原版 </script>\n下一步",
            storage="未确认",
            unknown="还没问",
            image=tests.sample_image(),
        )
        draft = self.client.get(self.url)
        self.assertNotContains(draft, "application/ld+json")
        self.assertNotContains(draft, 'id="coach"')
        self.publish()
        response = self.anon.get(self.url + "?read=fr", HTTP_ACCEPT_LANGUAGE="zh-CN")
        self.assertNotContains(response, "PRIVATE-STORY")
        self.assertContains(response, 'id="step-2"')
        data = json.loads(
            re.search(
                r'<script type="application/ld\+json">(.*?)</script>', response.content.decode()
            )[1]
        )
        self.assertEqual(data["@type"], "Recipe")
        self.assertEqual(data["url"], "http://testserver" + self.url)
        self.assertEqual(data["recipeInstructions"][0]["text"], "原版 </script>")
        self.assertEqual(data["recipeIngredient"][0]["value"], "少许")
        self.assertEqual(data["recipeIngredient"][0]["unitText"], "未知")
        self.assertEqual(data["version"], 1)
        self.assertIn("image", data)
        for k in ("recipeYield", "cookTime", "nutrition", "recipeCuisine"):
            self.assertNotIn(k, data)
        guide = response.context["teaching_prompt"]
        for text in [
            "每次只教一步",
            "#step-N",
            "独立的纯文本代码块里只放一行完整地址",
            "AI 调整建议",
            "生熟分开",
            "未测量",
            "还没问",
            "少许",
            self.url + "?write=practice#write",
        ]:
            self.assertIn(text, guide)
        for text in ("PRIVATE-STORY", "private-login", "picture/"):
            self.assertNotIn(text, guide)
        rows = guide.splitlines()
        handoff = json.loads(next(s for s in rows if s.startswith('{"format"')))
        handoff.update(result="模拟反馈", items=[dict(action="remove", ref=1)])
        self.assertEqual(practice.parse(json.dumps(handoff), self.p)[1][0]["ref"], 1)
        item = self.p.book.memories.get(kind="photo")
        path = item.get_absolute_url() + "change/"
        self.client.post(path, dict(action="hide"))
        self.assertNotIn("image", self.anon.get(self.url).context["structured"])
        preview = self.client.post(path, dict(action="preview"))
        self.assertNotContains(preview, 'name="consent"')
        self.client.post(path, dict(action="publish", token=preview.context["token"]))
        self.assertIn("image", self.anon.get(self.url).context["structured"])
        self.client.post(path, dict(action="hide"))
        self.assertNotIn("image", self.anon.get(self.url).context["structured"])
        self.assertEqual(
            list(Confirmation.objects.order_by("pk").values_list("purpose", flat=True)),
            ["recipe", "photo-public", "photo-withdrawn", "photo-public", "photo-withdrawn"],
        )
        self.client.post(self.url + "action/", dict(action="withdraw"))
        self.assertNotContains(self.client.get(self.url), "application/ld+json")
        self.assertEqual(self.anon.get(self.url).status_code, 404)

    def test_register_once_and_share_without_repeating(self):
        signup = self.anon.get("/signup/")
        self.assertContains(signup, 'href="/terms/"')
        self.assertNotContains(signup, "checked")
        self.assertContains(self.anon.get("/terms/"), TERMS_VERSION)
        email = "test-reader@example.com"
        fields = dict(
            username=email,
            nickname="桂花糖",
            code=request_signup_code(self.anon, email),
            password1="example-G8_d02tYs!",
            password2="example-G8_d02tYs!",
            family="test",
        )
        for bad in [
            dict(country="CN"),
            dict(authority="on"),
            dict(authority="on", country="TW"),
            dict(authority="on", country="CN", region="US-CA"),
        ]:
            self.assertEqual(self.anon.post("/signup/", dict(fields, **bad)).status_code, 200)
        self.assertFalse(Confirmation.objects.exists())
        self.assertEqual(
            self.anon.post(
                "/signup/", dict(fields, authority="on", country="CN", region="北京")
            ).status_code,
            302,
        )
        record = Confirmation.objects.get()
        self.assertEqual(record.version, TERMS_VERSION)
        self.assertIsNotNone(record.recorded_at)
        self.assertEqual(record.family.home_region, "CN-BJ")
        self.save()
        self.publish()
        response = self.anon.get(self.url)
        for text in ('name="aggregate"', 'name="share_origin"', 'name="support_country"'):
            self.assertNotContains(response, text)
        send = dict(action="note", kind="success", result="TEST")
        self.anon.post(self.url + "action/", dict(send, image=tests.sample_image()))
        self.assertTrue(Note.objects.get().picture)
        n = Note.objects.get()
        self.assertEqual((n.country, n.region, n.share_origin), ("CN", "CN-BJ", True))
