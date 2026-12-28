from django.test import TestCase

from . import tests
from .models import Book, SupportOrigin


class Favorites(TestCase):
    save = tests.Journey.save
    publish = tests.Journey.publish
    url_list = "/mine/stars/"

    def setUp(self):
        tests.Journey.setUp(self)
        self.save(image=tests.sample_image())
        self.publish()
        self.reader = self.other.family
        self.reader.home_country = "US"
        self.reader.save()
        self.book = self.p.book
        self.action = self.url + "action/"
        self.guest.post(self.action, {"action": "star"})
        self.star = self.book.stars.through.objects.get(book=self.book, family=self.reader)

    def test_private_collection_latest_public_version_only(self):
        self.assertRedirects(
            self.anon.get(self.url_list), "/login/?next=/mine/stars/", fetch_redirect_response=False
        )
        self.assertNotContains(self.client.get(self.url_list), self.form["pride"])
        self.assertContains(self.guest.get("/mine/account/"), self.url_list)
        self.assertNotContains(self.anon.get(self.home.get_absolute_url()), self.url_list)
        new = self.book.pages.create(number=2, doc={**self.p.doc, "pride": "UNPUBLISHED"})
        response = self.guest.get(self.url_list)
        self.assertIn("no-store", response["Cache-Control"])
        self.assertContains(response, self.form["pride"])
        self.assertContains(response, self.url + "picture/")
        cover = self.book.memories.get(kind="photo")
        self.client.post(cover.get_absolute_url() + "change/", {"action": "hide"})
        self.assertNotContains(self.guest.get(self.url_list), self.url + "picture/")
        self.assertNotContains(response, "UNPUBLISHED")
        new.approved = True
        new.save()
        response = self.guest.get(self.url_list)
        self.assertContains(response, new.get_absolute_url())
        self.assertNotContains(response, self.form["pride"])

    def test_revoke_without_reading_source(self):
        self.assertTrue(SupportOrigin.objects.filter(book=self.book, family=self.reader).exists())
        self.book.agreements.add(self.reader)
        self.reader.blocked.add(self.home)
        for state in ("blocked", "hidden", "withdrawn"):
            if state == "hidden":
                self.reader.blocked.clear()
                Book.objects.filter(pk=self.book.pk).update(hidden=True)
            if state == "withdrawn":
                Book.objects.filter(pk=self.book.pk).update(hidden=False, public=False)
            for path in (self.url_list, "/mine/agreements/"):
                response = self.guest.get(path)
                self.assertNotContains(response, self.form["pride"])
                self.assertNotContains(response, self.home.name)
                self.assertNotContains(response, self.url)
        self.assertEqual(self.guest.post(self.url_list, {"remove": self.star.pk}).status_code, 302)
        self.assertFalse(self.book.stars.exists())
        self.assertFalse(SupportOrigin.objects.exists())
        self.assertTrue(self.book.agreements.exists())
        agreement = self.book.agreements.through.objects.get(book=self.book)
        self.guest.post("/mine/agreements/", {"remove": agreement.pk})
        self.assertFalse(self.book.agreements.exists())

    def test_stale_or_foreign_removal(self):
        data = {"remove": self.star.pk}
        self.assertEqual(self.client.post(self.url_list, data).status_code, 404)
        self.assertTrue(self.book.stars.exists())
        self.guest.post(self.action, {"action": "unstar"})
        self.guest.post(self.action, {"action": "star"})
        self.assertEqual(self.guest.post(self.url_list, data).status_code, 404)
        self.assertTrue(self.book.stars.exists())
        self.assertTrue(SupportOrigin.objects.exists())

    def test_recent_first_and_last_page_removal(self):
        for _ in range(18):
            Book.objects.create(family=self.home).stars.add(self.reader)
        self.assertNotContains(self.guest.get(self.url_list), self.form["pride"])
        last = self.url_list + "?page=2"
        self.assertContains(self.guest.get(last), self.form["pride"])
        response = self.guest.post(last, {"remove": self.star.pk}, follow=True)
        self.assertEqual(response.context["entries"].number, 1)
        self.assertEqual(len(response.context["entries"]), 18)
