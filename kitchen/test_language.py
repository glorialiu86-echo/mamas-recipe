"""Browser negotiation, saved choices and original documents are independent."""

from django.test import Client, TestCase, override_settings

from . import tests, translations
from .models import CoverTranslation, CoverUsage


class Languages(TestCase):
    setUp = tests.Journey.setUp
    save = tests.Journey.save
    publish = tests.Journey.publish

    def test_local_counts_keep_machine_values_separate(self):
        from django.utils.translation import override

        from .templatetags.words import honor_count

        with override("de"):
            self.assertEqual(honor_count("star", 12345), "12.345 Sterne")
        with override("en"):
            self.assertEqual(honor_count("star", 12345), "12,345 Stars")

    def test_negotiate(self):
        for languages, ui, reader in (
            ("zh-TW, en;q=0.9", "zh-hans", "zh"),
            ("pt-BR,es;q=0.2", "pt", "pt"),
            ("de;q=0, fr-CA;q=0.7,es;q=0.9", "es", "es"),
            ("nl-NL, *;q=0.8", "en", "nl"),
            ("*", "en", "en"),
            ("", "en", "en"),
        ):
            response = self.anon.get("/", HTTP_ACCEPT_LANGUAGE=languages)
            self.assertEqual(response.headers["Content-Language"], ui)
            self.assertEqual(translations.preferred(response.wsgi_request), reader)
            self.assertNotIn("django_language", response.cookies)

    def test_cookie_login_and_independent_account_settings(self):
        choose = self.anon.post("/language/", {"language": "fr", "next": "https://other.example/"})
        self.assertEqual(choose.url, "/")
        self.assertEqual(choose.cookies["django_language"]["max-age"], 365 * 86400)
        self.assertEqual(
            self.anon.get("/", HTTP_ACCEPT_LANGUAGE="es").headers["Content-Language"], "fr"
        )
        self.assertEqual(self.anon.post("/language/", {"language": "ru"}).status_code, 400)
        self.assertEqual(self.anon.post("/language/", {"reading_language": "ja"}).status_code, 400)
        self.manager.set_password("language-test")
        self.manager.save()
        self.anon.post("/login/", {"username": self.manager.username, "password": "language-test"})
        self.home.refresh_from_db()
        self.assertEqual(self.home.ui_language, "fr")
        self.client.force_login(self.manager)
        self.client.post("/language/", {"reading_language": "es", "next": "/mine/"})
        self.client.post("/language/", {"language": "ko"})
        device = Client()
        device.cookies["django_language"] = "en"
        device.force_login(self.manager)
        request = device.get("/", HTTP_ACCEPT_LANGUAGE="de").wsgi_request
        self.assertEqual((request.LANGUAGE_CODE, request.reader_target), ("ko", "ko"))
        device.post("/language/", {"reading_language": "es"})
        self.save(language="it")
        self.publish()
        self.assertEqual(self.p.doc["language"], "it")
        self.p.translations = {"es": ["ES " + line for line in translations.lines(self.p.doc)]}
        self.p.save(update_fields=["translations"])
        preferred_version = device.get(self.url)
        self.assertTrue(preferred_version.context["p"].chosen)
        self.assertContains(preferred_version, 'property="og:title" content="ES TEST 饺子"')
        self.assertContains(device.get(self.url + "?read=original"), '<title>TEST 饺子 ·')
        self.assertFalse(device.get(self.url + "?read=original").context["p"].chosen)
        device.post("/language/", {"reading_language": ""})
        response = device.get(self.url)
        self.assertTrue(response.context["p"].missing_translation)
        self.assertIn("from it into ko", response.context["translation_request"])
        self.assertFalse(CoverTranslation.objects.exists())
        self.assertFalse(CoverUsage.objects.exists())

    @override_settings(
        DEBUG=False,
        SECURE_SSL_REDIRECT=False,
        STORAGES={
            "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
        },
    )
    def test_public_errors(self):
        self.assertContains(
            self.anon.get("/missing/", HTTP_ACCEPT_LANGUAGE="es"),
            "Esta página no está disponible",
            status_code=404,
        )
        response = Client(enforce_csrf_checks=True).post(
            "/language/", {"language": "en"}, HTTP_ACCEPT_LANGUAGE="ja"
        )
        self.assertContains(response, "ページを更新", status_code=403)
