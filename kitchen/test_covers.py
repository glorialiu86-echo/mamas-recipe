import json
from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import TestCase, override_settings

from . import covers, places, translations
from .models import Book, CoverTranslation, CoverUsage, Family, Page


@override_settings(COVER_QUEUE=True, COVER_DAILY_FEN=1, COVER_RPM=2)
class ShortCards(TestCase):
    def setUp(self):
        family = Family.objects.create(
            manager=User.objects.create_user("home"), name="secret family"
        )
        self.book = Book.objects.create(public=True, family=family)
        self.p = Page.objects.create(
            book=self.book,
            number=1,
            approved=True,
            doc=dict(
                title="饺子",
                pride="我妈最厉害！",
                cook="secret name",
                country="CN",
                region="山东",
                city="secret city",
                language="zh",
                ingredients=[dict(name="面粉", amount="secret amount", unit="")],
                steps=["secret step"],
                story="secret story",
                cues="",
                conditions="",
            ),
        )
        self.reply = (json.dumps(dict(title="jiaozi", pride="¡Mi mamá es la mejor!")), 298, 47)

    def ask(self, target="es", page=None):
        return self.client.get(
            "/cards/translation/", {"ids": (page or self.p).pk}, HTTP_ACCEPT_LANGUAGE=target
        ).json()

    def test_origin_and_dedup(self):
        key = covers.identity(self.p, "es")
        self.assertEqual(self.ask("zh"), {})
        self.assertEqual(self.ask("xx"), {})
        with patch("kitchen.short_provider.translate", return_value=self.reply) as call:
            for _ in range(2):
                self.assertEqual(self.ask(), {key: None})
            call.assert_not_called()
            self.assertTrue(covers.run_one())
            self.assertFalse(covers.run_one())
            call.assert_called_once_with(
                dict(
                    source="zh",
                    target="es",
                    origin={"country": "CN", "region": "山东"},
                    ingredients=["面粉"],
                    title="饺子",
                    pride="我妈最厉害！",
                )
            )
            self.assertEqual(self.ask()[key]["title"], "jiaozi")
            self.assertEqual(CoverUsage.objects.get().micro_yuan, 116)
            new = Page.objects.create(
                book=self.book, number=2, approved=True, doc={**self.p.doc, "steps": ["changed"]}
            )
            self.assertEqual(self.ask(page=new)[key]["title"], "jiaozi")
            self.assertEqual(self.ask(), {})
            new.doc["country"] = "ES"
            new.save()
            self.assertNotEqual(covers.identity(new, "es"), key)
            self.assertNotIn(key, self.ask(page=new))
            self.assertEqual(CoverTranslation.objects.get(pk=key).ready["title"], "jiaozi")
            self.assertFalse(
                "jiaozi"
                in self.client.get(
                    new.get_absolute_url(), HTTP_ACCEPT_LANGUAGE="es"
                ).content.decode()
            )

    def test_family_first_and_withdrawal(self):
        self.ask()
        self.p.translations = {"es": ["ES " + s for s in translations.lines(self.p.doc)]}
        self.p.save()
        self.assertFalse(covers.run_one())
        self.assertEqual(self.ask(), {})
        self.assertContains(self.client.get("/", HTTP_ACCEPT_LANGUAGE="es"), "ES 饺子")
        self.ask("en")
        self.book.public = False
        self.book.save()
        self.assertFalse(covers.run_one())
        self.assertEqual(self.ask("en"), {})
        self.assertFalse(CoverUsage.objects.exists())

    def test_limits(self):
        self.ask()
        self.ask("fr")
        self.ask("ko")
        with self.settings(COVER_DAILY_FEN=0):
            self.assertFalse(covers.run_one())
        with patch("kitchen.short_provider.translate", side_effect=TimeoutError):
            self.assertTrue(covers.run_one())
            self.assertEqual(self.ask(), {})
            self.assertTrue(covers.run_one())
            self.assertFalse(covers.run_one())
        self.assertEqual(CoverUsage.objects.filter(status="failed").count(), 2)
        self.assertFalse(CoverTranslation.objects.exclude(ready={}).exists())

    def test_bad_responses(self):
        for raw in [
            "{}",
            '{"title":"a","pride":"b","extra":1}',
            '{"title":"a","pride":"b 15"}',
            '{"title":"a","pride":"https://example.org"}',
        ]:
            with self.assertRaises(ValueError):
                covers.validated(raw, self.p.doc)

    def test_iso(self):
        self.assertEqual(places.region("US", "Wisconsin", "zh"), "威斯康星州")
        self.assertEqual(places.region("CN", "四川省", "en"), "Sichuan")
        self.assertEqual(places.region("US", "四川省", "en"), "")

    def test_custom_credit_combined_then_reused(self):
        self.p.doc["relation"] = "楼下的干妈"
        self.p.save()
        reply = json.dumps(
            {"title": "jiaozi", "pride": "I love it!", "relation": "My godmother downstairs"}
        )
        self.ask("en")
        with patch("kitchen.short_provider.translate", return_value=(reply, 300, 41)) as call:
            self.assertTrue(covers.run_one())
            self.assertFalse(covers.run_one())
            sent = call.call_args.args[0]
            self.assertEqual(sent["relation"], "楼下的干妈")
            self.assertNotIn("secret", repr(sent))
            self.assertContains(
                self.client.get("/", HTTP_ACCEPT_LANGUAGE="en"), "My godmother downstairs"
            )
            self.p.doc["title"] = "另一道菜"
            self.p.save()
            self.ask("en")
            call.return_value = self.reply
            self.assertTrue(covers.run_one())
            self.assertNotIn("relation", call.call_args.args[0])

    def test_family_translation_only_custom_label_needs_work(self):
        self.p.translations = {"es": ["ES " + s for s in translations.lines(self.p.doc)]}
        self.p.doc["relation"] = "邻居"
        self.p.save()
        self.assertEqual(self.ask(), {})
        self.assertContains(self.client.get("/", HTTP_ACCEPT_LANGUAGE="es"), "Vecino o vecina")
        self.p.doc["relation"] = "大院的王师傅"
        self.p.save()
        self.ask()
        with patch(
            "kitchen.short_provider.translate", return_value=('{"relation":"Maestro Wang"}', 52, 9)
        ) as call:
            self.assertTrue(covers.run_one())
            call.assert_called_once_with(dict(source="zh", target="es", relation="大院的王师傅"))
            response = self.client.get("/", HTTP_ACCEPT_LANGUAGE="es")
            self.assertContains(response, "ES 饺子")
            self.assertContains(response, "Maestro Wang")
            self.assertContains(response, "secret family")

    def test_highlights_use_same_translation_and_cache(self):
        self.p.doc.update(steps=["对折2次"], highlights=["对折2次"])
        self.p.save()
        result = dict(title="Jiaozi", pride="¡Mi mamá!", highlights=["Doblar 2 veces"])
        key = covers.identity(self.p, "es")
        with patch(
            "kitchen.short_provider.translate", return_value=(json.dumps(result), 340, 58)
        ) as call:
            self.assertEqual(self.ask(), {key: None})
            self.assertTrue(covers.run_one())
            self.assertEqual(self.ask()[key], result)
            self.assertEqual(call.call_args.args[0]["highlights"], ["对折2次"])
            for _ in range(2):
                poster = self.client.get(self.p.get_absolute_url() + "card/?art=1&lang=es").json()[
                    "content"
                ]
                self.assertEqual(poster["highlights"], result["highlights"])
                self.assertEqual(poster["quote"], self.p.doc["pride"])
            self.assertFalse(covers.run_one())
            call.assert_called_once()
        for invalid in [[], ["Doblar 3 veces"], "Doblar 2 veces", ["Doblar 2 veces", "extra"]]:
            with self.assertRaises(ValueError):
                covers.validated(
                    json.dumps({**result, "highlights": invalid}), covers.payload(self.p, "es")
                )
        self.p.doc["highlights"] = ["对折"]
        self.assertNotEqual(key, covers.identity(self.p, "es"))
