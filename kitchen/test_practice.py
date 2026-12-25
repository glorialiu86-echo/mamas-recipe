import json

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase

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

    def test_normalize_whole_batch_first(self):
        same = self.row(("0.5", "kg"), ("1000", "克"))
        self.assertEqual(
            (same["symbol"], same["delta"], same["label"]), ("", "", "Same proportion")
        )
        more = self.row(("100", "g"), ("0.25", "kg"))
        self.assertEqual((more["symbol"], more["delta"]), ("↑", "25%"))
        less = self.row(("1/2", "L"), ("750", "毫升"))
        self.assertEqual((less["symbol"], less["delta"]), ("↓", "25%"))

    def test_unknowns_only_display_facts(self):
        for amount, unit, opts in [
            ("100", "g", dict(comparable=False)),
            ("100", "g", dict(actual_yield="4 people")),
            ("100", "g", dict(actual_yield="3–4份")),
            ("100", "ml", {}),
            ("100", "cups", {}),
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
            "{}{}",
            json.dumps(self.raw) + json.dumps(self.raw),
            *[
                json.dumps({**self.raw, **changes})
                for changes in [
                    dict(version=2),
                    dict(recipe=999),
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
        self.assertFalse(Note.objects.exists())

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
