from django.contrib.auth.models import User
from django.test import TestCase

from . import media, tests
from .models import Book, Note, Tribute


class TributeTest(TestCase):
    save = tests.Journey.save
    publish = tests.Journey.publish

    def setUp(self):
        tests.Journey.setUp(self)
        self.words = "这是世界上最牛逼的饺子！"
        self.save(pride=self.words, image=tests.sample_image(), permission="on")
        self.publish()
        self.link = self.url + "thanks/"
        self.setup = self.link + "setup/"
        self.picture = self.p.book.memories.get(kind="photo")

    def preview(self, relation="daughter", **options):
        response = self.client.post(
            self.setup, dict(relation=relation, action="preview", **options)
        )
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "og:title")
        return response.context["token"]

    def confirm(self, token):
        return self.client.post(self.setup, dict(action="publish", token=token, consent=1))

    def test_authorization_and_verbatim_quote(self):
        self.assertEqual(self.guest.get(self.setup).status_code, 404)
        self.assertEqual(self.anon.get(self.link).status_code, 404)
        for fields in ({}, {"relation": "custom", "custom": "https://test.invalid"}):
            self.assertNotContains(self.client.post(self.setup, fields), 'name="token"')
        token = self.preview()
        self.assertEqual(self.anon.get(self.link).status_code, 404)
        self.assertEqual(
            self.client.post(self.setup, dict(action="publish", token=token)).status_code, 400
        )
        self.assertEqual(self.confirm(token).url, self.link)
        response = self.anon.get(self.link, HTTP_ACCEPT_LANGUAGE="zh-CN")
        self.assertContains(response, "我女儿说：" + self.words)
        self.assertNotContains(response, 'id="cook"')
        self.assertNotContains(response, 'id="likes"')
        self.assertNotContains(response, 'id="made"')
        for label in ("Star", "Fork", "/login/", "private-login", "/original/", "/picture/"):
            self.assertNotContains(response, label)
        for code, expected in [
            ("es", "Mi hija dice: "),
            ("en", "My daughter says: "),
            ("ja", "娘が言うには、"),
        ]:
            resp = self.anon.get(self.link, HTTP_ACCEPT_LANGUAGE=code)
            self.assertEqual(resp.context["headline"], expected + self.words)
        self.confirm(self.preview("custom", custom="外孙女"))
        with self.settings(ALLOWED_HOSTS=["family.example.org"]):
            resp = self.anon.get(
                self.link, HTTP_HOST="family.example.org", secure=True, HTTP_ACCEPT_LANGUAGE="zh-CN"
            )
            self.assertContains(resp, "我外孙女说：" + self.words)
            self.assertContains(resp, 'data-qr="data:image/png;base64,')
        self.assertNotContains(self.anon.get(self.url + "export/"), "外孙女")

    def test_private_and_stale_photos(self):
        photo = self.picture

        def select():
            return self.client.post(self.setup, dict(relation="son", photo=photo.pk))

        self.assertEqual(select().status_code, 404)
        photo.public = True
        photo.save()
        other = Book.objects.create(family=self.home).memories.create(
            kind="photo",
            public=True,
            portrait=media.fallback(self.home, tests.sample_image().read(), None),
        )
        self.assertEqual(
            self.client.post(self.setup, dict(relation="son", photo=other.pk)).status_code, 404
        )
        token = self.preview(photo=photo.pk)
        self.client.post(photo.get_absolute_url() + "change/", dict(action="hide"))
        self.assertEqual(self.confirm(token).status_code, 404)
        photo.refresh_from_db()
        photo.public = True
        photo.save()
        self.confirm(self.preview(photo=photo.pk))
        self.assertContains(self.anon.get(self.link), photo.get_absolute_url() + "image/")
        self.client.post(photo.get_absolute_url() + "change/", dict(action="hide"))
        self.assertNotContains(self.anon.get(self.link), photo.get_absolute_url())
        photo.refresh_from_db()
        photo.public = True
        photo.save()
        self.assertEqual(self.anon.get(self.link + "?check=1").json()["photo"], "")

    def test_only_published_success_reports_and_reversible_likes(self):
        self.confirm(self.preview())
        self.guest.post(self.url + "action/", dict(action="star"))
        self.p.book.stars.add(self.home)
        first = Note.objects.create(
            page=self.p,
            kind="success",
            family=self.other.family,
            country="FR",
            result="private detail not for card",
        )
        for kind, hidden, family in [
            ("success", True, self.other.family),
            ("attempt", False, self.other.family),
            ("success", False, self.home),
        ]:
            Note.objects.create(page=self.p, kind=kind, family=family, hidden=hidden, country="JP")
        Note.objects.create(page=self.p, kind="success", family=self.other.family, country="")
        response = self.anon.get(self.link, HTTP_ACCEPT_LANGUAGE="en")
        self.assertNotContains(response, "private detail not for card")
        self.assertEqual(response.context["places"], ["France"])
        self.assertEqual(response.context["made"], 2)
        self.assertEqual(response.context["likes"], 1)
        first.delete()
        self.guest.post(self.url + "action/", dict(action="unstar"))
        info = self.anon.get(self.link + "?check=1").json()
        self.assertEqual((info["likes"], info["made"], info["places"]), (0, 1, []))

    def test_withdrawal_is_independent(self):
        token = self.preview()
        self.confirm(token)
        self.client.post(self.setup, dict(action="withdraw"))
        self.assertEqual(self.confirm(token).status_code, 409)
        self.assertEqual(self.anon.get(self.link).status_code, 404)
        self.assertEqual(self.anon.get(self.url).status_code, 200)
        self.confirm(self.preview())
        self.client.post(self.url + "action/", dict(action="withdraw"))
        self.assertEqual(self.anon.get(self.link + "?check=1").status_code, 404)
        self.publish()
        self.assertEqual(self.anon.get(self.link).status_code, 404)
        self.confirm(self.preview())
        self.anon.post(
            f"/community/report/tribute/{Tribute.objects.get().pk}/", dict(reason="rights")
        )
        reviewer = User.objects.create(username="operator", is_superuser=True)
        self.guest.force_login(reviewer)
        self.guest.post(
            f"/community/case/{self.p.book.report_set.get().pk}/",
            dict(action="remove", text="rights"),
        )
        self.assertEqual(self.anon.get(self.link).status_code, 404)
        self.assertEqual(self.anon.get(self.url).status_code, 200)
