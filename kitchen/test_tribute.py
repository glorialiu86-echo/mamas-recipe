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

    def test_scanned_card_tracks_photo_permission_and_original_version(self):
        link = self.url + "card/"
        book = self.p.book
        book.pages.create(number=2, approved=True, doc={**self.p.doc, "title": "NEW VERSION"})
        portrait = self.picture.portrait
        portrait.sizes["mask"] = 100
        portrait.save()
        for visitor in (self.client, self.anon):
            response = visitor.get(link + "?utm_source=test")
            self.assertContains(response, self.words)
            self.assertContains(response, self.p.doc["title"])
            self.assertNotContains(response, "NEW VERSION")
            self.assertContains(response, f'class="scan-open btn" href="{self.url}"')
            self.assertNotContains(response, "data-cut")
            self.assertNotContains(response, "/picture/")
        self.picture.public = True
        self.picture.save()
        self.assertContains(self.anon.get(link), "data-cut=")
        self.client.post(self.picture.get_absolute_url() + "change/", dict(action="hide"))
        self.assertNotContains(self.anon.get(link), "/picture/")
        art = self.anon.get(link + "?art=1").json()["content"]
        self.assertFalse(art["photo"] or art["mask"])
        book.public = False
        book.save()
        for path in (link, link + "?art=1", self.url):
            self.assertEqual(self.anon.get(path).status_code, 404)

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
        self.assertContains(response, "快来看看我的全球后援会！")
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
            share_origin=True,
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
        art = self.link + "?art=1&lang=zh"
        self.assertEqual(
            self.anon.get(art).json()["content"]["awards"],
            [
                {"count": 1, "unit": "个", "label": "家庭为我点赞"},
                {"count": 2, "unit": "次", "label": "在别家成功复现"},
            ],
        )
        first.delete()
        self.guest.post(self.url + "action/", dict(action="unstar"))
        info = self.anon.get(self.link + "?check=1").json()
        self.assertEqual((info["likes"], info["made"], info["places"]), (0, 1, []))

    def test_removing_favorite_refreshes_poster_and_public_reach(self):
        self.confirm(self.preview())
        reader = self.other.family
        reader.home_country = "FR"
        reader.save()
        self.guest.post(self.url + "action/", dict(action="star"))
        check = self.link + "?check=1"
        art = self.link + "?art=1&lang=zh"
        self.assertEqual(self.anon.get(check).json()["likes"], 1)
        self.assertTrue(self.anon.get(check).json()["places"])
        self.assertEqual(self.anon.get(art).json()["content"]["awards"][0]["count"], 1)
        star = Book.stars.through.objects.get(family=reader, book=self.p.book)
        self.guest.post("/mine/stars/", {"remove": star.pk})
        current = self.anon.get(check).json()
        self.assertEqual((current["likes"], current["places"]), (0, []))
        self.assertEqual(self.anon.get(art).json()["content"]["awards"], [])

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

    def test_dual_posters_keep_origins_and_confirm_both_names(self):
        from unittest.mock import patch

        self.p.doc.update(relation="隔壁的师傅", cook="王师傅")
        self.p.save()
        child = self.url + "card/"
        self.assertEqual(self.anon.get(self.link + "?art=1").status_code, 404)
        self.assertNotContains(self.client.get(child + "?art=1"), "private-login")
        self.assertNotContains(
            self.client.post(
                self.setup, dict(relation="custom", custom="学生", reverse_en="https://example.org")
            ),
            'name="token"',
            status_code=400,
        )
        token = self.preview(
            "custom", custom="小徒弟", forward_en="Mentor next door", reverse_en="apprentice"
        )
        self.assertNotContains(self.anon.get(child), "Mentor next door")
        self.confirm(token)

        def poster(path, lang):
            return self.anon.get(path, dict(lang=lang, art=1)).json()["content"]

        with patch("kitchen.short_provider.translate") as model:
            for path in [child, self.link]:
                data = poster(path, "en")
                if path == child:
                    self.assertEqual(data["role"], "Mentor next door")
                    self.assertTrue(data["show_role"])
                    self.assertEqual(data["family"], self.home.name)
                    self.assertEqual(data["honors"], "")
                    self.assertEqual(poster(path, "original")["role"], "隔壁的师傅")
                else:
                    for key in ("family", "location", "role", "title", "highlights", "credit"):
                        self.assertNotIn(key, data)
                    self.assertEqual(data["awards"], [])
                    self.assertIn("apprentice", data["prefix"])
                    self.assertEqual(data["invite"], "Come see my global fan club!")
                    self.assertEqual(data["qr_path"], self.home.get_absolute_url())
                self.assertEqual(data["path"], path + "?lang=en")
                self.assertEqual(data["quote"], self.words)
                self.assertEqual(data["photo"], "")
            self.assertEqual(poster(child, "en")["prefix"], "")
            self.assertEqual(poster(self.link, "en")["prefix"], "My apprentice says: ")
            self.assertEqual(poster(self.link, "original")["prefix"], "我小徒弟说：")
            model.assert_not_called()
        self.client.post(self.setup, dict(action="withdraw"))
        self.assertNotContains(self.anon.get(child + "?art=1&lang=en"), "Mentor next door")

    def test_poster_previews_keep_only_explicit_share_language(self):
        from . import translations

        self.confirm(self.preview())
        self.p.translations = {"fr": ["FR " + line for line in translations.lines(self.p.doc)]}
        self.p.save()
        for path in (self.url + "card/", self.link):
            for lang, suffix in [("fr", "?lang=fr"), ("original", "?lang=original"), ("xx", "")]:
                response = self.anon.get(path, {"lang": lang, "ref": "private-filter"})
                self.assertContains(
                    response, f'property="og:url" content="http://testserver{path}{suffix}"'
                )
                self.assertNotIn(b"private-filter", response.content.split(b"</head>")[0])
                self.assertEqual(response.context["poster_info"]["path"], path + suffix)
                self.assertContains(response, self.words)
                if path.endswith("/card/") and lang == "fr":
                    self.assertContains(response, 'property="og:title" content="FR ')
                    self.assertContains(
                        response, f'property="og:description" content="{self.words}"'
                    )

    def test_teacher_student_and_independent_photo_authorization(self):
        self.p.doc.update(relation="老师")
        self.p.save()
        self.picture.public = True
        self.picture.save()
        self.confirm(self.preview("student"))

        def facts(path):
            return self.client.get(path + "?lang=en&art=1").json()["content"]

        self.assertEqual(facts(self.link)["prefix"], "My student says: ")
        self.assertEqual(facts(self.url + "card/")["role"], "Teacher")
        self.assertNotIn("role", facts(self.link))
        self.assertEqual(facts(self.link)["photo"], "")
        self.assertTrue(facts(self.url + "card/")["photo"])
        self.confirm(self.preview("neighbor", photo=self.picture.pk))
        link = facts(self.link)["photo"]
        self.assertEqual(facts(self.link)["prefix"], "My neighbor says: ")
        self.assertEqual(self.anon.get(link).status_code, 200)
        self.client.post(self.picture.get_absolute_url() + "change/", dict(action="hide"))
        for visitor in (self.client, self.anon):
            self.assertEqual(visitor.get(link).status_code, 404)
        self.assertEqual(facts(self.link)["photo"], "")
        self.assertEqual(facts(self.url + "card/")["photo"], "")

    def test_poster_avoids_repeating_short_role(self):
        self.p.doc.update(relation="爸爸", pride="我爸最棒！")
        self.p.save()
        data = self.anon.get(self.url + "card/?art=1&lang=en").json()["content"]
        self.assertFalse(data["show_role"])
        self.assertEqual(data["quote"], "我爸最棒！")


class HonorLabels(TestCase):
    def test_counts_follow_selected_language(self):
        from django.utils.translation import override

        from .locales import LANGUAGES
        from .templatetags.words import honor_count

        for lang, _ in LANGUAGES:
            with override(lang):
                for kind in ("star", "like", "made", "place"):
                    self.assertEqual(honor_count(kind, 0), "")
                    for value in (1, 2, 101):
                        label = honor_count(kind, value)
                        self.assertIn(str(value), label)
                        if lang != "en":
                            with override("en"):
                                self.assertNotEqual(label, honor_count(kind, value), lang)
        with override("en"):
            self.assertEqual(honor_count("made", 1), "1 successful recreation")
            self.assertEqual(honor_count("made", 2), "2 successful recreations")
