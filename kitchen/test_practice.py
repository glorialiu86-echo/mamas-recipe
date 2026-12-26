import json

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase
from django.utils.translation import override

from . import practice, protocol, tests
from .models import Note


class PortionMath(SimpleTestCase):
    def row(self, left, right, **changes):
        doc = dict(
            ingredients=[dict(name="TEST", amount=left[0], unit=left[1])], yield_text="2 servings"
        )
        data = dict(
            comparable=True,
            actual_yield="4份",
            items=[dict(action="amount", ref=1, amount=right[0], unit=right[1])],
        )
        return practice.compare(doc, {**data, **changes})[0]

    def test_multilingual_measured_amounts(self):
        units = [
            ("人", "克", "千克", "毫克", "升", "毫升"),
            ("people", "grams", "kilograms", "milligrams", "litres", "millilitres"),
            ("personas", "gramos", "kilogramos", "miligramos", "litros", "mililitros"),
            ("persone", "grammi", "chilogrammi", "milligrammi", "litri", "millilitri"),
            ("personnes", "grammes", "kilogrammes", "milligrammes", "litres", "millilitres"),
            ("人前", "グラム", "キログラム", "ミリグラム", "リットル", "ミリリットル"),
            ("pessoas", "gramas", "quilogramas", "miligramas", "litros", "mililitros"),
            ("Personen", "Gramm", "Kilogramm", "Milligramm", "Liter", "Milliliter"),
            ("인분", "그램", "킬로그램", "밀리그램", "리터", "밀리리터"),
        ]
        for people, grams, _, _, source_litre, _ in units:
            old = dict(
                name="TEST", amount="100", unit=grams, original="家里的一把", basis="measured"
            )
            doc = dict(yield_text=f"2 {people}", ingredients=[old])
            for diners, _, kg, mg, litre, ml in units:
                with self.subTest(source=people, target=diners):
                    item = dict(action="amount", ref=1, amount="¼", unit=kg)
                    data = dict(comparable=True, actual_yield=f"4 {diners}", items=[item])
                    row = practice.compare(doc, data)[0]
                    self.assertEqual((row["symbol"], row["delta"]), ("↑", "25%"))
                    self.assertEqual(row["before"], f"TEST 100 {grams} · 家里的一把")
                    self.assertEqual(row["after"], f"TEST ¼ {kg}")
                    self.assertEqual(practice.ratio(f"1 {grams}", f"1000 {mg}"), 1)
                    self.assertEqual(practice.ratio(f"1 {source_litre}", f"1000 {ml}"), 1)
                    self.assertIsNone(practice.ratio(f"1 {grams}", f"1 {litre}"))
                    self.assertIsNone(practice.ratio("2份", f"4 {diners}"))
                    item["basis"] = "estimated"
                    self.assertEqual(practice.compare(doc, data)[0]["delta"], "")

    def test_normalize_whole_batch_first(self):
        for locale, label in [
            ("zh-hans", "比例不变"),
            ("en", "Same proportion"),
            ("es", "Misma proporción"),
            ("it", "Stessa proporzione"),
            ("fr", "Même proportion"),
            ("ja", "同じ割合"),
            ("pt", "Mesma proporção"),
            ("de", "Gleiches Verhältnis"),
            ("ko", "같은 비율"),
        ]:
            with self.subTest(locale=locale), override(locale):
                same = self.row(("0.5", "kg"), ("1000", "克"))
                self.assertEqual((same["symbol"], same["delta"], same["label"]), ("", "", label))
                more = self.row(("100", "g"), ("0.25", "kg"))
                self.assertEqual((more["symbol"], more["delta"]), ("↑", "25%"))
                less = self.row(("1/2", "L"), ("750", "毫升"))
                self.assertEqual((less["symbol"], less["delta"]), ("↓", "25%"))

    def test_fractional_measures_preserve_original_spelling(self):
        for actual in ("1½", "1 1/2", "１　１／２", "1 1⁄2", "１．５", "1 ½"):
            with self.subTest(actual=actual):
                row = self.row(("⅗", "L"), (actual, "L"))
                self.assertEqual((row["symbol"], row["delta"]), ("↑", "25%"))
                self.assertEqual(row["before"], "TEST ⅗ L")
                self.assertEqual(row["after"], f"TEST {actual} L")
        self.assertEqual(practice.ratio("1½份", "3 servings"), 2)
        self.assertEqual(practice.ratio("½ kg", "５００ g"), 1)
        for raw in ("1-1/2", "1 3/2", "1 0/2", "1/0", "½½", "1 2", "1,5", "≈½", "²", "1.0½"):
            self.assertIsNone(practice.quantity(raw + " g"), raw)
        for unit in ("碗", "撮", "cups", "掌"):
            self.assertIsNone(practice.ratio("½" + unit, "1" + unit))

    def test_remaining_ingredient_never_looks_removed(self):
        for actual, expected in [("0.01", ">99.9%"), ("0.2", "99.9%"), ("199.99", "<0.1%")]:
            row = self.row(("100", "g"), (actual, "g"))
            self.assertEqual((row["symbol"], row["delta"]), ("↓", expected))

    def test_unknowns_only_display_facts(self):
        for amount, unit, opts in [
            ("100", "g", dict(comparable=False)),
            ("100", "g", dict(actual_yield="4 people")),
            ("100", "g", dict(actual_yield="3–4份")),
            ("100", "ml", {}),
            ("100", "cups", {}),
            ("1", "½ g", {}),
            ("1", "1/2 g", {}),
            ("¼", "kg", dict(comparable=False)),
            ("适量", "g", {}),
            ("1.2.3", "g", {}),
            ("0", "g", {}),
            ("", "", {}),
            ("1/0", "g", {}),
        ]:
            row = self.row(("150", "g"), (amount, unit), **opts)
            self.assertEqual((row["symbol"], row["delta"]), ("", ""))
            self.assertEqual(row["before"], "TEST 150 g")


class CookingNotes(TestCase):
    save = tests.Journey.save
    publish = tests.Journey.publish

    def setUp(self):
        tests.Journey.setUp(self)
        self.save(
            ingredients="原料甲 | 100 | g\n原料乙 | 20 | 克\n原料丙 | 未知 | 未知\n原料丁 | 未知 | 未知",
            yield_text="2份",
        )
        self.publish()
        self.action = self.url + "action/"
        self.base = dict(
            action="note", consent="on", kind="attempt", result="TEST result", country="CA"
        )
        self.raw = dict(
            format="mama/recreation/1",
            recipe=self.p.book_id,
            version=1,
            result="TEST result",
            source="TEST market",
            items=[dict(action="swap", ref=2, name="TEST")],
        )

    def rows(self, *items):
        data = {**self.base, "diff-TOTAL_FORMS": len(items), "diff-INITIAL_FORMS": 0}
        for i, item in enumerate(items):
            data.update({f"diff-{i}-{key}": value for key, value in item.items()})
        return data

    def test_coach_return_only_offers_preview_and_respects_access(self):
        url = self.url + "?write=practice#write"
        for viewer in (self.anon, self.guest):
            response = viewer.get(self.url)
            self.assertContains(response, 'id="coach-return"')
            self.assertIn("plain text code block", response.context["teaching_prompt"])
        owner = self.client.get(self.url)
        self.assertNotContains(owner, 'id="coach-return"')
        self.assertNotIn("mama/recreation/1", owner.context["teaching_prompt"])
        self.assertIn("Family original", owner.context["teaching_prompt"])
        welcome = self.anon.get(url)
        for path in ("login", "signup"):
            self.assertContains(welcome, f"/{path}/?next={self.url}%3Fwrite%3Dpractice%23write")
        self.assertNotContains(welcome, 'name="raw"')
        self.assertNotContains(self.client.get(url), 'value="practice"')
        entry = self.guest.get(url)
        self.assertContains(entry, 'value="practice"', count=1)
        self.assertNotContains(entry, 'value="note"')
        self.assertContains(self.guest.get(self.url + "?write=1#write"), 'value="note"')
        self.home.blocked.add(self.other.family)
        self.assertNotContains(self.guest.get(url), 'value="practice"')
        blocked = self.guest.get(self.url)
        self.assertNotContains(blocked, 'id="coach-return"')
        self.assertNotIn("?write=practice", blocked.context["teaching_prompt"])
        self.home.blocked.clear()
        self.client.post(self.action, dict(action="withdraw"))
        self.assertEqual(self.guest.get(url).status_code, 404)

    def test_preview_never_creates_note_or_grants_consent(self):
        text = "Here is the reply\n```json\n" + json.dumps(self.raw) + "\n```"
        for payload in [
            dict(raw=text),
            dict(document=SimpleUploadedFile("letter.txt", text.encode())),
        ]:
            preview = self.guest.post(self.action, dict(action="practice", **payload))
            form = preview.context["reply"]
            self.assertTrue(form.preview)
            self.assertEqual(form.initial["result"], self.raw["result"])
            self.assertNotIn("consent", form.fields)
            self.assertFalse(form["permission"].value())
            self.assertFalse(form["kind"].value())
            self.assertFalse(form.diffs.forms[0]["confirm"].value())
            self.assertNotIn(self.p.doc["pride"], form.prompt)
        self.assertFalse(Note.objects.exists())

    def test_bad_input_is_repairable(self):
        for raw in [
            "bad",
            '{"recipe":17,"version":1,"result":"PRIVATE_NOTE"',
            '{"result":"PRIVATE_NOTE"}',
            "{}{}",
            json.dumps(self.raw) + json.dumps(self.raw),
            *[
                json.dumps({**self.raw, **changes})
                for changes in [
                    dict(share_origin=True),
                    dict(comparable=True),
                    dict(kind="success"),
                    dict(items=[dict(action="remove", ref=2, confirm=True)]),
                    dict(items=[dict(action="amount", ref=1.0, amount="1")]),
                    dict(items=[dict(action="remove", ref=99)]),
                    dict(items=[dict(action="swap", ref=2)]),
                    dict(items=[dict(action="add", ref=1, name="no")]),
                    dict(result="\x00"),
                    dict(items=[dict(action="remove", ref=1)] * 2),
                ]
            ],
        ]:
            r = self.guest.post(self.action, dict(action="practice", raw=raw))
            self.assertContains(r, 'id="repair-text"')
            self.assertNotContains(r, 'value="note"')
            repair = r.context["reply"].repair
            self.assertIn("mama/recreation/1", repair)
            self.assertNotIn("PRIVATE_NOTE", repair)
            self.assertNotIn("原料甲", repair)
            self.assertNotIn('"version": 1', repair)
            self.assertNotIn('"recipe": ' + str(self.p.book_id), repair)
        self.assertFalse(Note.objects.exists())

    def test_wrong_origin_is_not_a_format_error(self):
        for change in (
            dict(version=2),
            dict(recipe=999),
            dict(version=2**80),
            dict(version=True),
            dict(recipe=str(self.p.book_id)),
            dict(version=None),
        ):
            with self.subTest(change=change):
                raw = json.dumps({**self.raw, **change, "result": "TEST PRIVATE INPUT"})
                response = self.guest.post(self.action, dict(action="practice", raw=raw))
                self.assertContains(response, 'id="practice-origin"')
                self.assertNotContains(response, 'id="repair-text"')
                self.assertNotContains(response, 'id="practice-return"')
                self.assertNotContains(response, "TEST PRIVATE INPUT")
        self.assertFalse(Note.objects.exists())

    def test_only_offer_a_still_public_revision_of_the_same_recipe(self):
        from .models import Page

        other = Page.objects.create(
            book=self.p.book, number=2, doc={**self.p.doc, "title": "NONPUBLIC_TEST"}
        )
        payload = dict(action="practice", raw=json.dumps({**self.raw, "version": 2}))
        unavailable = self.guest.post(self.action, payload)
        self.assertNotContains(unavailable, "NONPUBLIC_TEST")
        self.assertNotContains(unavailable, 'id="practice-return"')
        other.approved = True
        other.save()
        response = self.guest.post(self.action, payload)
        self.assertContains(response, 'id="practice-return"')
        self.assertContains(response, other.get_absolute_url() + "action/#write")
        self.assertNotContains(response, 'id="repair-text"')
        other.approved = False
        other.save()
        self.assertEqual(
            self.guest.post(other.get_absolute_url() + "action/", payload).status_code, 404
        )
        self.assertFalse(Note.objects.exists())

    def test_other_versions_link_only_to_visible_cooking_notes(self):
        book = self.p.book
        other = book.pages.create(number=2, approved=True, doc={**self.p.doc, "title": "TEST V2"})
        draft = book.pages.create(number=3, doc={**self.p.doc, "title": "TEST DRAFT"})

        def post(page, kind, **kwargs):
            return page.notes.create(
                family=self.other.family, kind=kind, result="V1 FEEDBACK", **kwargs
            )

        post(draft, "success")
        post(self.p, "attempt", hidden=True)
        post(self.p, "safety")
        self.assertNotContains(self.anon.get(other.get_absolute_url()), 'id="practice-versions"')
        first = post(self.p, "success")
        latest = post(self.p, "attempt")
        post(self.p, "safety")
        target = self.url + f"#letter-{latest.pk}"
        for path in [book.get_absolute_url(), other.get_absolute_url()]:
            response = self.anon.get(path)
            self.assertContains(response, f'href="{target}"', count=1)
            self.assertContains(response, "v1 (2)")
            self.assertNotContains(response, "V1 FEEDBACK")
            self.assertNotContains(response, "TEST DRAFT")
            self.assertEqual(response.context["success"], 0)
        self.assertNotContains(self.anon.get(self.url), 'id="practice-versions"')
        self.assertNotContains(self.client.get(draft.get_absolute_url()), 'id="practice-versions"')
        self.home.blocked.add(self.other.family)
        self.assertNotContains(self.client.get(other.get_absolute_url()), 'id="practice-versions"')
        self.assertContains(self.anon.get(other.get_absolute_url()), target)
        latest.hidden = True
        latest.save()
        response = self.anon.get(other.get_absolute_url())
        self.assertContains(response, self.url + f"#letter-{first.pk}")
        self.assertContains(response, "v1 (1)")
        self.p.approved = False
        self.p.save()
        self.assertNotContains(self.anon.get(other.get_absolute_url()), 'id="practice-versions"')

    def test_reader_language_does_not_change_source_or_invent_a_location(self):
        from .locales import LANGUAGES, READING

        for code, name in LANGUAGES[2:]:
            response = self.guest.get(self.url, HTTP_ACCEPT_LANGUAGE=code)
            self.assertIn(
                READING["Import your cooking notes"][code], response.context["teaching_prompt"]
            )
            for prompt in (response.context["teaching_prompt"], response.context["reply"].prompt):
                self.assertIn(f"{name} ({code})", prompt.splitlines()[0])
                self.assertIn("原料甲", prompt)
                self.assertNotIn("private-login", prompt)
                self.assertIn('"version": 1', prompt)
                self.assertIn("mama/recreation/1", prompt)

    def test_form_line_endings_match_import_limits(self):
        source = "A" * 498 + "\n" + "B" * 501
        reason = "A" * 199 + "\n" + "B" * 200
        data = self.rows(dict(action="add", name="TEST", reason=reason.replace("\n", "\r\n")))
        data["source"] = source.replace("\n", "\r\n")
        for key in ("source", "diff-0-reason"):
            response = self.guest.post(self.action, {**data, key: data[key] + "!"})
            self.assertEqual(response.status_code, 200)
            self.assertFalse(Note.objects.exists())
        self.assertEqual(self.guest.post(self.action, data).status_code, 302)
        note = Note.objects.get()
        self.assertEqual(note.practice["source"], source)
        self.assertEqual(note.practice["items"][0]["reason"], reason)

    def test_confirm_and_version(self):
        before = self.p.doc
        for item in [
            dict(action="remove", ref=3),
            dict(action="swap", ref=2, name="TEST"),
            dict(action="amount", ref=99, amount="2"),
        ]:
            r = self.guest.post(self.action, self.rows(item))
            self.assertEqual(r.status_code, 200)
            self.assertFalse(Note.objects.exists())
        data = self.rows(
            dict(action="amount", ref=1, amount="250", unit="g"),
            dict(action="swap", ref=2, name="TEST other", confirm="on", reason="TEST reason"),
            dict(action="remove", ref=3, confirm="on"),
            dict(action="add", name="TEST extra"),
        )
        data.update(
            actual_yield="4份",
            comparable="on",
            source="TEST market",
            substitutions="TEST switch",
            changes="TEST change",
            effect="TEST effect",
            problems="TEST issue",
        )
        self.assertEqual(self.guest.post(self.action, data).status_code, 302)
        note = Note.objects.get()
        self.assertEqual(note.page, self.p)
        self.assertEqual(note.family, self.other.family)
        self.assertFalse(note.share_origin)
        self.p.refresh_from_db()
        self.assertEqual(before, self.p.doc)
        self.save()
        self.publish()
        self.assertFalse(self.p.notes.exists())
        detail = self.anon.get(note.get_absolute_url())
        for fact in [
            "↑",
            "25%",
            "↔",
            "−",
            "+",
            "TEST market",
            "TEST other",
            "TEST reason",
            "TEST effect",
            "TEST issue",
            "TEST change",
            "Canada",
            "v1",
        ]:
            self.assertContains(detail, fact)
        self.assertNotContains(detail, "原料丁")
        exported = self.anon.get(note.page.get_absolute_url() + "export/").json()
        protocol.parse(json.dumps(exported))
        self.assertEqual(exported["responses"][0]["practice"], note.practice)
        self.assertNotIn("practice", exported["recipe"])

    def test_unchanged_quick_share_and_moderation(self):
        self.guest.post(
            self.action, {**self.base, "image": tests.sample_image(), "permission": "on"}
        )
        n = Note.objects.get()
        self.assertTrue(n.picture)
        self.assertEqual(n.practice, {})
        self.guest.post(self.action, {**self.base, "source": "https://example.com/sales"})
        self.assertTrue(Note.objects.exclude(pk=n.pk).get().hidden)
        self.assertNotContains(self.anon.get(self.url), "example.com/sales")
