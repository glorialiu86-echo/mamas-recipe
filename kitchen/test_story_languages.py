import json

from django.test import TestCase, override_settings

from . import tests, translations
from .models import Confirmation, CoverTranslation, Report


@override_settings(COVER_QUEUE=True)
class MemoryReading(TestCase):
    save = tests.Journey.save
    publish = tests.Journey.publish
    share_memory = tests.Journey.share_memory

    def setUp(self):
        tests.Journey.setUp(self)
        self.save(story="TEST STORY 12", title="RECIPE-ONLY")
        self.publish()
        self.item = self.p.book.memories.get(kind="story")
        self.item.book.memories.create(kind="first", text="PRIVATE-ONLY")
        self.share_memory(self.item)
        self.item.refresh_from_db()
        self.link = self.item.get_absolute_url()
        self.editor = self.link + "languages/"
        self.change = self.link + "change/"
        self.data = dict(
            revision=self.item.revision,
            bundle=json.dumps({"en": ["ENGLISH-ONLY 12"], "it": ["ITALIAN-ONLY 12"]}),
        )

    def test_review_translate_read_and_withdraw_independently(self):
        self.assertEqual(self.guest.post(self.editor, self.data).status_code, 404)
        self.assertEqual(self.guest.get(self.editor).status_code, 404)
        response = self.client.get(self.editor)
        self.assertEqual(response.context["source"], [self.item.text])
        for private in ("RECIPE-ONLY", "PRIVATE-ONLY", "浙江省", "private-login"):
            self.assertNotContains(response, private)
        self.assertRedirects(self.client.post(self.editor, self.data), self.link)
        self.assertTrue(
            Confirmation.objects.filter(purpose="story-translation", subject=self.item.pk).exists()
        )
        preferred = self.anon.get(self.link, HTTP_ACCEPT_LANGUAGE="it")
        self.assertContains(preferred, "ITALIAN-ONLY 12")
        self.assertContains(preferred, 'href="?read=original"')
        self.assertNotContains(preferred, 'href="?read=en"')
        original = self.anon.get(self.link + "?read=original", HTTP_ACCEPT_LANGUAGE="it")
        self.assertNotContains(original, "ITALIAN-ONLY")
        self.assertContains(original, "TEST STORY 12")
        self.assertContains(original, f'class="under memory-reading-toggle" href="{self.link}"')
        translated = self.anon.get(self.link + "?read=it", HTTP_ACCEPT_LANGUAGE="fr")
        self.assertContains(translated, "ITALIAN-ONLY 12")
        self.assertContains(translated, "Translate this family memory into fr.")
        self.assertContains(translated, "TEST STORY 12")
        for private in ("ENGLISH-ONLY", "PRIVATE-ONLY", "浙江省", "private-login"):
            self.assertNotContains(translated, private)
        self.assertFalse(CoverTranslation.objects.exists())
        for link in (self.url + "export/", self.url + "card/", self.url + "languages/"):
            response = self.client.get(link)
            self.assertEqual(response.status_code, 200)
            for secret in ("ITALIAN-ONLY", "ENGLISH-ONLY", "TEST STORY", "PRIVATE-ONLY"):
                self.assertNotContains(response, secret)
        self.item.refresh_from_db()
        self.client.post(self.editor, dict(remove="it", revision=self.item.revision))
        self.assertNotContains(self.anon.get(self.link + "?read=it"), "ITALIAN-ONLY")
        self.assertContains(self.anon.get(self.link + "?read=en"), "ENGLISH-ONLY")
        self.client.post(self.change, dict(action="hide"))
        self.assertEqual(self.anon.get(self.link + "?read=en").status_code, 404)
        self.assertEqual(self.client.get(self.editor).status_code, 404)
        preview = self.client.post(self.change, dict(action="preview"))
        self.assertContains(preview, "ENGLISH-ONLY")
        self.assertNotContains(self.anon.get(self.url), "TEST STORY")

    def test_mismatched_old_units_remain_editable_but_never_shared(self):
        self.item.text = "测试 ½ kg"
        self.item.translations = {"en": ["BAD ½ g"], "es": ["OK ½ kg"]}
        self.item.save()
        self.assertContains(self.client.get(self.editor), "BAD ½ g")
        response = self.anon.get(self.link + "?read=en")
        self.assertNotContains(response, "BAD ½ g")
        self.assertNotContains(response, 'href="?read=en"')
        self.assertContains(response, "测试 ½ kg")
        self.assertContains(self.anon.get(self.link + "?read=es"), "OK ½ kg")

    def test_no_stale_or_invalid_translation(self):
        for bad in (
            dict(bundle='{"it":["IT 12"]}'),
            dict(bundle='{"en":["altered 15"]}'),
            dict(bundle='{"en":["url 12 https://example.org"]}'),
            dict(bundle='{"en":["12","extra"]}'),
        ):
            self.assertEqual(self.client.post(self.editor, {**self.data, **bad}).status_code, 200)
            self.item.refresh_from_db()
            self.assertFalse(self.item.translations)
        self.client.post(self.editor, self.data)
        self.client.post(self.change, dict(action="edit", text="DIFFERENT 12"))
        self.item.refresh_from_db()
        self.assertFalse(self.item.translations)
        self.share_memory(self.item)
        self.client.post(self.editor, self.data)
        self.assertNotContains(self.anon.get(self.link + "?read=en"), "ENGLISH-ONLY")
        self.item.refresh_from_db()
        self.anon.post(f"/community/report/memory/{self.item.pk}/", dict(reason="test"))
        self.assertTrue(Report.objects.filter(kind="memory").exists())
        self.client.post(self.editor, {**self.data, "revision": self.item.revision})
        self.item.refresh_from_db()
        self.assertFalse(self.item.translations)

    def test_fallback_language_matches_shelf_and_recipe(self):
        headers = {"HTTP_ACCEPT_LANGUAGE": "nl-NL,es;q=0.8,en;q=0.7"}
        shelf = self.anon.get("/", **headers)
        self.assertEqual(shelf.context["cards"][0].target, "es")
        self.assertEqual(shelf.wsgi_request.LANGUAGE_CODE, "es")
        result = self.anon.get("/cards/translation/", dict(ids=self.p.pk), **headers)
        self.assertEqual(result.status_code, 200)
        self.assertEqual(CoverTranslation.objects.get().target, "es")
        self.assertEqual(self.anon.get(self.url, **headers).context["p"].reader_target, "es")
        self.anon.cookies["django_language"] = "fr"
        self.assertEqual(self.anon.get(self.link, **headers).context["target"], "fr")
        self.assertEqual(translations.preferred(self.anon.get("/", **headers).wsgi_request), "fr")
