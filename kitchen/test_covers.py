import hashlib
import json
from io import StringIO
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase, TransactionTestCase, override_settings

from . import covers, places, short_provider, translations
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

    def test_poll_returns_only_current_family_caption_for_the_open_language(self):
        self.p.doc["relation"] = "大院的王师傅"
        self.p.translations = {"es": ["ES " + line for line in translations.lines(self.p.doc)]}
        self.p.save()
        twin = Book.objects.create(public=True, family=self.book.family).pages.create(
            number=1, approved=True, doc=self.p.doc
        )
        main = covers.identity(twin, "es")
        role = covers.role_key(twin, "es")
        CoverTranslation.objects.create(
            pk=main, target="es", page=twin, ready={"title": "MACHINE", "pride": "MACHINE!"}
        )

        def poll(language="es"):
            return self.client.get(
                "/cards/translation/",
                {"ids": f"{self.p.pk},{twin.pk}", "target": "es"},
                HTTP_ACCEPT_LANGUAGE=language,
            ).json()

        self.assertEqual(poll("fr"), {})
        self.assertEqual(CoverTranslation.objects.count(), 1)
        key = f"family:{self.p.pk}"
        expected = {"title": "ES 饺子", "pride": "ES 我妈最厉害！", "role": role}
        self.assertEqual(
            poll(),
            {
                key: expected,
                main + role: None,
                role: None,
                "partial:" + main + role: {"title": "MACHINE", "pride": "MACHINE!"},
            },
        )
        CoverTranslation.objects.filter(pk=role).update(ready={"relation": "TEST ROLE"}, due=None)
        result = poll()
        self.assertEqual(result[key], expected)
        self.assertEqual(result[main + role]["title"], "MACHINE")
        self.assertEqual(result[role], {"relation": "TEST ROLE"})
        self.assertNotIn("secret", repr(result))
        self.book.public = False
        self.book.save()
        self.assertNotIn(key, poll())
        self.assertFalse(CoverUsage.objects.exists())

    def test_shared_caption_does_not_wait_for_another_custom_role(self):
        self.p.doc["relation"] = "大院的王师傅"
        self.p.save()
        other = Book.objects.create(public=True, family=self.book.family).pages.create(
            number=1, approved=True, doc={**self.p.doc, "relation": "楼下的李师傅"}
        )
        main = covers.identity(other, "es")

        def poll():
            return self.client.get(
                "/cards/translation/",
                {"ids": f"{self.p.pk},{other.pk}", "target": "es"},
                HTTP_ACCEPT_LANGUAGE="es",
            ).json()

        poll()
        first = CoverTranslation.objects.get().page
        second = other if first.pk == self.p.pk else self.p
        key = main + covers.role_key(second, "es")
        caption = json.loads(self.reply[0])
        with patch(
            "kitchen.short_provider.translate",
            side_effect=[
                (json.dumps({**caption, "relation": "Primero"}), 80, 40),
                ('{"relation":"Segundo"}', 60, 20),
            ],
        ) as provider:
            self.assertTrue(covers.run_one())
            for _ in range(2):
                data = poll()
                self.assertIsNone(data[key])
                self.assertEqual(data["partial:" + key], caption)
                self.assertEqual(data[main + covers.role_key(first, "es")]["relation"], "Primero")
            self.assertTrue(covers.run_one())
            provider.assert_called_with(
                dict(source="zh", target="es", relation=second.doc["relation"])
            )
            self.assertEqual(provider.call_count, 2)
            self.assertEqual(poll()[key], {**caption, "relation": "Segundo"})
            self.assertNotIn("partial:" + key, poll())
            self.assertFalse(covers.run_one())

    def test_ready_role_can_arrive_first_without_exposing_a_hidden_card(self):
        self.p.doc["relation"] = "楼下的李师傅"
        self.p.save()
        role = covers.role_key(self.p, "es")
        key = covers.identity(self.p, "es") + role
        ready = {"relation": "TEST ROLE"}
        CoverTranslation.objects.create(pk=role, target="es", page=self.p, ready=ready)

        def poll():
            return self.client.get(
                "/cards/translation/", {"ids": self.p.pk, "target": "es"}, HTTP_ACCEPT_LANGUAGE="es"
            ).json()

        self.assertEqual(self.ask(), {key: None})
        self.assertEqual(poll(), {key: None, "partial:" + key: ready})
        self.book.hidden = True
        self.book.save()
        self.assertEqual(poll(), {})
        self.assertFalse(covers.run_one())
        self.assertFalse(CoverUsage.objects.exists())

    def test_unusable_old_family_measurement_does_not_stall_caption(self):
        self.p.doc["steps"] = ["secret ½ kg"]
        self.p.translations = {
            "es": [s.replace("½ kg", "½ g") for s in translations.lines(self.p.doc)]
        }
        self.p.save()
        key = covers.identity(self.p, "es")
        self.assertEqual(self.ask(), {key: None})
        with patch("kitchen.short_provider.translate", return_value=self.reply) as provider:
            self.assertTrue(covers.run_one())
            self.assertNotIn("secret", repr(provider.call_args))
            self.assertEqual(self.ask()[key], json.loads(self.reply[0]))
            self.assertFalse(covers.run_one())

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

    def test_fractional_unit_survives_public_reading_and_sharing(self):
        self.p.doc["highlights"] = ["测试 ½ kg"]
        lines = translations.lines(self.p.doc)
        good = ["TEST " + line for line in lines]
        bad = [line.replace("½ kg", "½ g") for line in good]
        with self.assertRaises(ValueError):
            translations.validate_bundle(json.dumps({"en": bad}), self.p.doc)
        caption = dict(title="TEST", pride="TEST!", highlights=["BAD ½ g"])
        with self.assertRaises(ValueError):
            covers.validated(json.dumps(caption), self.p.doc)
        # Old saved replies and cached highlights predate the stricter check.
        self.p.translations = {"es": bad, "en": good}
        self.p.save()
        key = covers.identity(self.p, "fr")
        CoverTranslation.objects.create(pk=key, page=self.p, target="fr", ready=caption)
        path = self.p.get_absolute_url()
        self.assertNotContains(self.client.get(path + "?read=es"), 'href="?read=es"')
        self.assertNotContains(self.client.get(path + "?read=es"), "½ g")
        self.assertFalse(self.p.search_tags.filter(kind="title", value="test").exists())
        for target in ("es", "fr"):
            card = self.client.get(path + "card/", {"lang": target})
            self.assertNotContains(card, "½ g")
            self.assertContains(card, "½ kg")
        exported = self.client.get(path + "export/").json()
        self.assertEqual(exported["translations"], [{"language": "en", "lines": good}])
        self.assertEqual(self.ask("fr"), {})
        self.assertFalse(CoverUsage.objects.exists())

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

    def test_details_never_leave_the_worker_or_invalidate_captions(self):
        self.p.doc.update(steps=["对折2次"], highlights=["对折2次"])
        self.p.save()
        key = covers.identity(self.p, "es")
        with patch("kitchen.short_provider.translate", return_value=self.reply) as call:
            self.assertEqual(self.ask(), {key: None})
            self.assertTrue(covers.run_one())
            self.assertEqual(self.ask()[key], json.loads(self.reply[0]))
            self.assertEqual(
                set(call.call_args.args[0]), {"source", "target", "origin", "title", "pride"}
            )
            poster = self.client.get(self.p.get_absolute_url() + "card/?art=1&lang=es").json()[
                "content"
            ]
            self.assertEqual(poster["title"], "jiaozi")
            self.assertTrue(poster["machine_title"])
            self.assertEqual(poster["highlights"], ["对折2次"])
            self.assertEqual(poster["quote"], self.p.doc["pride"])
            self.p.doc.update(
                highlights=["新亮点"], ingredients=[dict(name="新食材")], steps=["新步骤"]
            )
            self.p.save()
            self.assertEqual(key, covers.identity(self.p, "es"))
            self.assertEqual(self.ask()[key], json.loads(self.reply[0]))
            self.assertFalse(covers.run_one())
            call.assert_called_once()

    def test_provider_rejects_recipe_fields_before_reading_credentials(self):
        with patch("kitchen.short_provider.credentials") as credentials:
            for key in ["ingredients", "steps", "highlights", "city", "story"]:
                with self.assertRaises(ValueError):
                    short_provider.translate({**covers.payload(self.p, "es"), key: ["secret"]})
            credentials.assert_not_called()

    def test_bounded_warmup_uses_only_current_public_captions(self):
        self.book.pages.create(
            number=2, approved=False, doc={**self.p.doc, "title": "private draft"}
        )
        for attrs in [dict(public=False), dict(public=True, hidden=True)]:
            Book.objects.create(family=self.book.family, **attrs).pages.create(
                number=1, approved=True, doc={**self.p.doc, "title": "private title"}
            )
        with patch("kitchen.short_provider.translate", return_value=self.reply) as call:
            for lang in ["zh", "es", "es"]:
                call_command("translate_covers", "--warm", lang, "--limit", "1", stdout=StringIO())
            call.assert_not_called()
            self.assertEqual(CoverTranslation.objects.get().page, self.p)
            self.assertTrue(covers.run_one())
            call_command("translate_covers", "--warm", "es", stdout=StringIO())
            self.assertFalse(covers.run_one())
            call.assert_called_once()

    def test_reuse_legacy_caption_without_copying_details_or_requesting_a_model(self):
        self.p.doc.update(highlights=["对折2次"])
        self.p.save()
        data = dict(covers.payload(self.p, "es"), ingredients=["面粉"], highlights=["对折2次"])
        legacy = hashlib.sha256(
            ("cover-v1" + json.dumps(data, sort_keys=True)).encode()
        ).hexdigest()
        ready = json.loads(self.reply[0])
        CoverTranslation.objects.create(
            pk=legacy, target="es", page=self.p, ready=dict(ready, highlights=["Doblar 2 veces"])
        )
        latest = self.book.pages.create(
            number=2, approved=True, doc={**self.p.doc, "ingredients": [], "highlights": []}
        )
        with patch("kitchen.short_provider.translate") as call:
            for _ in range(2):
                call_command("translate_covers", "--reuse", stdout=StringIO())
            self.assertEqual(self.ask(page=latest), {covers.identity(latest, "es"): ready})
            self.assertEqual(CoverTranslation.objects.count(), 2)
            self.assertFalse(covers.run_one())
            call.assert_not_called()

    def test_batch_queries_do_not_grow_per_card(self):
        from django.db import connection
        from django.test.utils import CaptureQueriesContext

        pages = [self.p]
        for i in range(17):
            book = Book.objects.create(public=True, family=self.book.family)
            pages.append(
                Page.objects.create(
                    book=book,
                    number=1,
                    approved=True,
                    doc={**self.p.doc, "title": f"TEST-{i}", "relation": "街角的小姨"},
                )
            )
        ids = ",".join(str(p.pk) for p in pages)

        def poll():
            with CaptureQueriesContext(connection) as queries:
                result = self.client.get(
                    "/cards/translation/", {"ids": ids}, HTTP_ACCEPT_LANGUAGE="es"
                ).json()
            return result, len(queries)

        first, cold = poll()
        pending, waiting = poll()
        self.assertEqual(first, pending)
        self.assertEqual(len(first), 18)
        self.assertTrue(all(v is None for v in first.values()))
        self.assertEqual(CoverTranslation.objects.count(), 18)
        self.assertFalse(CoverUsage.objects.exists())
        CoverTranslation.objects.update(ready={"title": "Test", "pride": "Test!"}, due=None)
        CoverTranslation.objects.create(
            pk=covers.role_key(pages[-1], "es"),
            page=pages[-1],
            target="es",
            ready={"relation": "TEST ROLE"},
        )
        result, warm = poll()
        self.assertEqual(sum("relation" in v for v in result.values()), 17)
        self.assertLessEqual((cold + waiting + warm), 12, (cold, waiting, warm))

    def test_method_update_during_translation_uses_one_call(self):
        key = covers.identity(self.p, "es")
        self.ask()

        def respond(data):
            self.book.pages.create(
                number=2, approved=True, doc={**self.p.doc, "steps": ["updated"]}
            )
            return self.reply

        with patch("kitchen.short_provider.translate", side_effect=respond) as call:
            self.assertTrue(covers.run_one())
            self.assertEqual(self.ask(), {})
            self.assertEqual(self.ask(page=self.book.latest)[key], json.loads(self.reply[0]))
            self.assertFalse(covers.run_one())
            call.assert_called_once()

    def test_changed_caption_or_withdrawal_during_translation_discards_reply(self):
        self.ask()

        def change(data):
            self.book.pages.create(number=2, approved=True, doc={**self.p.doc, "pride": "新原话！"})
            return self.reply

        def withdraw(data):
            self.book.public = False
            self.book.save()
            return self.reply

        for callback in (change, withdraw):
            with patch("kitchen.short_provider.translate", side_effect=callback):
                self.assertTrue(covers.run_one())
                self.assertFalse(CoverTranslation.objects.exists())
                self.ask(page=self.book.latest)
        self.assertFalse(CoverTranslation.objects.exists())

    def test_same_caption_new_custom_credit_does_not_reuse_old_label(self):
        self.p.doc["relation"] = "街角的小姨"
        self.p.save()
        self.ask()

        def respond(data):
            self.book.pages.create(
                number=2, approved=True, doc={**self.p.doc, "relation": "楼下的干妈"}
            )
            return json.dumps({**json.loads(self.reply[0]), "relation": "Old role"}), 90, 30

        with patch("kitchen.short_provider.translate", side_effect=respond):
            self.assertTrue(covers.run_one())
        self.assertFalse(CoverTranslation.objects.filter(pk=covers.role_key(self.p, "es")).exists())
        self.ask(page=self.book.latest)
        with patch(
            "kitchen.short_provider.translate", return_value=('{"relation":"New role"}', 60, 20)
        ) as call:
            self.assertTrue(covers.run_one())
            call.assert_called_once_with(dict(source="zh", target="es", relation="楼下的干妈"))
        data = list(self.ask(page=self.book.latest).values())[0]
        self.assertEqual(data["relation"], "New role")
        self.assertEqual(data["title"], "jiaozi")


@override_settings(COVER_QUEUE=True, COVER_DAILY_FEN=1, COVER_RPM=2)
class ConcurrentCards(TransactionTestCase):
    def test_shared_cold_card(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier

        from django.db import connections
        from django.test import Client

        family = Family.objects.create(manager=User.objects.create_user("batch"), name="TEST")
        page = Book.objects.create(family=family, public=True).pages.create(
            number=1,
            approved=True,
            doc=dict(
                title="TEST",
                pride="TEST!",
                language="zh",
                country="CN",
                region="浙江",
                relation="街角的小姨",
                ingredients=[],
                steps=[],
            ),
        )
        barrier = Barrier(8, timeout=5)

        def read(_):
            try:
                client = Client()
                barrier.wait()
                return client.get(
                    "/cards/translation/", {"ids": page.pk}, HTTP_ACCEPT_LANGUAGE="es"
                ).json()
            finally:
                connections.close_all()

        reply = json.dumps(dict(title="Test", pride="¡Test!", relation="Test role"))
        with patch("kitchen.short_provider.translate", return_value=(reply, 50, 20)) as provider:
            with ThreadPoolExecutor(max_workers=8) as pool:
                answers = list(pool.map(read, range(8)))
                self.assertEqual(CoverTranslation.objects.count(), 1)
                self.assertEqual(
                    answers, [{covers.identity(page, "es") + covers.role_key(page, "es"): None}] * 8
                )
                provider.assert_not_called()
                self.assertTrue(covers.run_one())
                cached = list(pool.map(read, range(8)))
            self.assertFalse(covers.run_one())
            self.assertEqual(CoverUsage.objects.count(), 1)
            provider.assert_called_once()
            for answer in cached:
                self.assertEqual(list(answer.values()), [json.loads(reply)])
