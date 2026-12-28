import json

from django.test import TestCase

from . import forms, intake, measures, practice, protocol, tests, translations
from .models import Page


class HouseholdMeasures(TestCase):
    def test_written_counts_do_not_hide_changed_quantities(self):
        source = ["炒一炒，五阶", "一个", "十二次，18 g"]
        target = ["5階層", "1個", "12回、18 g"]
        self.assertTrue(translations.matching_measures(source, target))
        self.assertTrue(translations.matching_measures(target, source))
        for wrong in ("2回、18 g", "12回、18 kg", "12回、19 g", "12回"):
            self.assertFalse(translations.same_numbers(source[-1], wrong))
        self.assertFalse(translations.same_numbers("五阶", "6階層"))
        self.assertFalse(translations.same_numbers("一百次", "1回"))

    def test_written_numbers_across_recipe_languages(self):
        for word in ("五", "five", "cinco", "quinto", "cinq", "quinta", "fünf", "다섯"):
            self.assertTrue(translations.same_numbers(word, "5階層"))
            self.assertTrue(translations.same_numbers("5階層", word))
            for wrong in ("50", "6", "5 g", "5%", "-5", "5/6", "5°C"):
                self.assertFalse(translations.same_numbers(word, wrong))
        self.assertFalse(translations.same_numbers("someone", "1"))
        self.assertFalse(translations.same_numbers("five, 12 kg", "5, 12 g"))

    share_memory = tests.Journey.share_memory
    publish = tests.Journey.publish

    def setUp(self):
        tests.Journey.setUp(self)
        self.rows = [
            dict(
                name="盐",
                amount="10",
                unit="g",
                original="妈妈用两根手指捏一撮盐",
                basis="measured",
            ),
            dict(name="水", amount="", unit="", original="水没过第一节指关节"),
            dict(name="油", amount="", unit="", original="油倒进去，刚好盖住锅底"),
            dict(name="肉", amount="", unit="", original="爸爸的手掌那么大一块肉"),
            dict(name="TEST", amount="⅛", unit="kg", original="测试量具", basis="measured"),
            dict(name="测试项", amount="10", unit="g", original="测试原话", basis="estimated"),
        ]
        self.raw = json.dumps(
            dict(
                format="mama/1",
                recipe=dict(
                    title="TEST",
                    cook="TEST",
                    language="zh",
                    country="CN",
                    region="浙江",
                    ingredients=self.rows,
                    steps=["把食材拌匀。"],
                    yield_text="2份",
                ),
            )
        )
        preview = self.client.post("/record/", {"import": "", "raw": self.raw})
        self.assertContains(preview, "≈ 10 g")
        self.client.post(
            "/record/", {"preview": preview.context["token"], "pride": "TEST", "relation": "妈妈"}
        )
        self.p = Page.objects.get()
        self.url = self.p.get_absolute_url()
        self.publish()

    def test_multipart_pride_matches_editor_lines_before_length_validation(self):
        url = self.p.book.get_absolute_url() + "edit/?revise=1"
        pride = "家" * 89 + "\n" + "味" * 90
        posted = pride.replace("\n", "\r\n")
        payload = {
            "preview": self.client.get(url).context["token"],
            "pride": posted,
            "editor_translations": tests.translated_document(dict(self.p.doc, pride=pride)),
        }
        response = self.client.post(url, payload, HTTP_X_ALBUM_SAVE="preview")
        self.assertEqual(response.status_code, 200, response.content)
        saved = self.p.book.latest
        self.assertEqual(saved.doc["pride"], pride)
        self.assertIn(pride, saved.translations["en"])
        self.assertTrue(forms.Review({"pride": posted + "！"}).has_error("pride", "max_length"))

    def test_roundtrip(self):
        page = self.anon.get(self.url, HTTP_ACCEPT_LANGUAGE="zh-CN")
        self.assertContains(page, "AI 估算")
        self.assertContains(page, "水没过第一节指关节")
        self.assertContains(page, ">油倒进去，刚好盖住锅底</span>")
        self.assertEqual(page.context["structured"]["recipeIngredient"][-1]["value"], "≈ 10")
        self.assertNotIn("value", page.context["structured"]["recipeIngredient"][1])
        self.assertIn(self.rows[0]["original"], page.context["teaching_prompt"])
        self.assertContains(page, "⅛ kg")
        item = page.context["structured"]["recipeIngredient"][4]
        self.assertEqual(
            (item["value"], item["unitText"], item["description"]), ("⅛", "kg", "测试量具")
        )
        for key in ("teaching_prompt", "translation_request"):
            payload = json.loads(page.context[key].splitlines()[-1])
            self.assertEqual(
                payload["ingredients"], [{k: v for k, v in row.items() if v} for row in self.rows]
            )
        exported = self.anon.get(self.url + "export/").content.decode()
        self.assertEqual(protocol.parse(exported)["recipe"]["ingredients"], self.rows)
        self.assertEqual(intake.unpack(exported)["ingredients"], self.rows)
        editor = forms.initial(self.p.doc)
        self.assertEqual(
            [measures.parse_row(s) for s in editor["ingredients"].splitlines()], self.rows
        )
        source = translations.lines(self.p.doc)
        self.assertIn(self.rows[0]["original"], source)
        bundle = {
            "en": ["Mom's two-finger pinch" if s == self.rows[0]["original"] else s for s in source]
        }
        self.p.translations = translations.validate_bundle(json.dumps(bundle), self.p.doc)
        self.p.save()
        self.assertContains(self.anon.get(self.url + "?read=en"), "Mom&#x27;s two-finger pinch")
        for basis in (None, "estimated"):
            packet = json.loads(self.raw)
            row = packet["recipe"]["ingredients"][0]
            if basis:
                row.update(unit="", basis=basis)
            else:
                row.pop("basis")
            with self.assertRaises(protocol.FieldError):
                intake.unpack(json.dumps(packet))

    def test_diff_keeps_reference_and_never_converts_estimates(self):
        for ref, delta in [(1, "50%"), (2, ""), (5, "88%"), (6, "")]:
            result = practice.compare(
                self.p.doc,
                dict(
                    actual_yield="2份",
                    comparable=True,
                    items=[dict(action="amount", ref=ref, amount="15", unit="g")],
                ),
            )[0]
            self.assertIn(self.rows[ref - 1]["original"], result["before"])
            self.assertEqual(result["delta"], delta)
        for unit in ("撮", "碗", "指节", "手掌"):
            self.assertIsNone(practice.ratio("1" + unit, "2" + unit))

    def test_album_control(self):
        manage = self.p.book.get_absolute_url() + "memories/"
        self.client.post(manage, dict(photos=[tests.sample_image()], measure="on"))
        photo = self.p.book.memories.get(kind="measure")
        link = photo.get_absolute_url()
        self.assertNotContains(self.anon.get(self.url), link)
        self.share_memory(photo)
        self.assertContains(self.anon.get(self.url), link + "image/", count=1)
        self.assertNotContains(self.anon.get(self.url + "export/"), link)
        self.client.post(link + "change/", dict(action="hide"))
        self.assertNotContains(self.anon.get(self.url), link)
        self.assertEqual(self.anon.get(link + "image/").status_code, 404)
