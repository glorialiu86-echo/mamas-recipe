from datetime import date
from unittest.mock import patch

from django.test import TestCase

from . import alignments, tests
from .models import Book, Page


class RecipeAlignment(TestCase):
    save = tests.Journey.save
    publish = tests.Journey.publish

    def setUp(self):
        tests.Journey.setUp(self)
        self.save(relation="爸爸")
        self.publish()
        self.action = self.url + "action/"
        self.book = self.p.book

    def test_weeks(self):
        for month, day, role in [
            (5, 2, ""),
            (5, 3, "mom"),
            (5, 9, "mom"),
            (5, 10, ""),
            (6, 13, ""),
            (6, 14, "dad"),
            (6, 20, "dad"),
            (6, 21, ""),
        ]:
            with patch(
                "kitchen.alignments.timezone.localdate", return_value=date(2027, month, day)
            ):
                self.assertEqual(alignments.season(), role)

    def test_classification(self):
        self.assertEqual(self.book.alignment, "good")
        self.assertNotIn("alignment", self.p.doc)
        self.assertEqual(
            self.guest.post(self.action, dict(action="classify", alignment="evil")).status_code, 404
        )
        self.assertEqual(
            self.client.post(self.action, dict(action="classify", alignment="other")).status_code,
            400,
        )
        self.client.post(self.action, dict(action="classify", alignment="neutral"))
        self.book.refresh_from_db()
        self.assertEqual(self.book.alignment, "neutral")
        self.assertEqual(self.book.pages.count(), 1)
        self.assertNotIn("alignment", self.anon.get(self.url + "export/").json()["recipe"])
        self.assertEqual(
            self.client.post("/record/", dict(**self.form, alignment="other")).status_code, 200
        )
        self.assertEqual(Page.objects.count(), 1)

    @patch("kitchen.alignments.season", return_value="dad")
    def test_independent_agreements(self, season):
        vote = dict(action="agree", alignment="good")
        self.assertEqual(self.client.post(self.action, vote).status_code, 404)
        self.assertEqual(self.anon.post(self.action, vote).status_code, 302)
        self.guest.post(self.action, dict(action="star"))
        for _ in range(2):
            self.assertEqual(self.guest.post(self.action, vote).status_code, 302)
        self.assertEqual(self.book.agreements.count(), 1)
        self.assertEqual(self.book.stars.count(), 1)
        season.return_value = ""
        self.assertNotContains(self.anon.get(self.url), "I agree with this call")
        self.guest.post(self.action, dict(action="unagree"))
        self.assertEqual(self.book.agreements.count(), 0)
        self.assertEqual(self.guest.post(self.action, vote).status_code, 404)
        season.return_value = "mom"
        self.assertEqual(self.guest.post(self.action, vote).status_code, 404)
        season.return_value = "dad"
        self.guest.post(self.action, vote)
        self.client.post(self.action, dict(action="classify", alignment="evil"))
        self.assertEqual(self.guest.post(self.action, vote).status_code, 409)
        self.assertEqual(self.book.agreements.count(), 0)
        self.assertEqual(self.book.stars.count(), 1)
        self.home.blocked.add(self.other.family)
        self.assertEqual(
            self.guest.post(self.action, dict(action="agree", alignment="evil")).status_code, 404
        )

    def test_visible_distribution_and_topics(self):
        for side, role in [
            ("evil", "Dad"),
            ("neutral", "父亲"),
            ("neutral", "grandfather"),
            ("good", "Mamá"),
        ]:
            self.save(alignment=side, relation=role)
            self.publish()
        self.save(alignment="evil")
        hidden = Book.objects.create(family=self.home, alignment="evil", hidden=True, public=True)
        hidden.pages.create(number=1, approved=True, doc=self.p.doc)
        self.book.pages.create(number=2, approved=True, doc=self.book.latest.doc)
        self.book.pages.create(number=3, doc=self.book.latest.doc)
        for who in (self.anon, self.client):
            rows = who.get(self.home.get_absolute_url()).context["alignment_stats"]
            self.assertEqual([r["count"] for r in rows], [2, 1, 2])
            self.assertEqual([r["percent"] for r in rows], [40, 20, 40])
        for role in ("mom", "dad"):
            for side in Book.Alignment.values:
                url = f"/search/?parent={role}&alignment={side}"
                response = self.anon.get(url)
                self.assertContains(response, f"{side.title()} {role.title()} Recipes")
                self.assertEqual(
                    response.context["cards"].paginator.count, int(role == "dad" or side == "good")
                )
        self.assertEqual(self.anon.get("/search/?parent=dad&alignment=joke").status_code, 400)
        self.assertFalse(
            self.anon.get("/search/?parent=dad&alignment=good&q=abcxyz").context["cards"]
        )
