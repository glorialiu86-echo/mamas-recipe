"""Language selection across home, public reading, account and independent sessions."""

import json
import secrets

from django.contrib.auth.models import User
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from playwright.sync_api import expect, sync_playwright

from .models import Book, Family, Page


class LocalizedJourney(StaticLiveServerTestCase):
    def test_read_and_return(self):
        home = Family.objects.create(manager=User.objects.create_user("author"), name="外婆家")
        dish = Page.objects.create(
            book=Book.objects.create(public=True, family=home),
            number=1,
            approved=True,
            doc=dict(
                language="zh",
                title="外婆的拌黄瓜",
                pride="一盘不够！",
                cook="外婆",
                country="CN",
                region="浙江",
                ingredients=[dict(name="黄瓜", amount="200", unit="g")],
                steps=["拍碎。"],
            ),
            translations={
                "en": [
                    "Grandma’s cucumber salad",
                    "One plate is never enough!",
                    "Cucumber",
                    "Smash.",
                ],
                "es": [
                    "Ensalada de pepino de la abuela",
                    "¡Un plato nunca basta!",
                    "Pepino",
                    "Machacar.",
                ],
            },
        )
        story = dish.book.memories.create(
            kind="story",
            text="外婆家的夏天",
            public=True,
            translations={"es": ["Verano en casa de la abuela"], "en": ["Summer at Grandma’s"]},
        )
        password = secrets.token_urlsafe(18)
        Family.objects.create(
            manager=User.objects.create_user("visitor", password=password), name="Unser Zuhause"
        )
        base = self.live_server_url
        url = base + dish.get_absolute_url()

        def login(tab):
            tab.goto(base + "/login/?next=/mine/")
            tab.fill('[name="username"]', "visitor")
            tab.fill('[name="password"]', password)
            tab.click('form:has([name="password"]) button')
            tab.click(".account-link")
            tab.click('.account-menu a[href="/mine/settings/"]')
            expect(tab.locator("#reading-language")).to_be_visible()

        def fits(tab):
            self.assertTrue(tab.evaluate("document.documentElement.scrollWidth <= innerWidth"))

        with sync_playwright() as pw, pw.webkit.launch() as mobile, pw.chromium.launch() as desktop:
            tab = mobile.new_page(
                locale="es-MX", viewport=dict(width=320, height=740), is_mobile=True
            )
            tab.set_default_timeout(5000)
            tab.add_init_script("""Object.defineProperty(navigator, 'clipboard', {
                value:{writeText:async text=>window.copied=text}
            })""")
            tab.goto(base + "/")
            expect(tab.locator("html")).to_have_attribute("lang", "es")
            expect(tab.locator(".card-title .reading")).to_have_text(dish.translations["es"][0])
            fits(tab)
            tab.click("#shelf-switch")
            expect(tab.locator(".card-title .source")).to_be_visible()
            tab.click(".card-title")
            expect(tab.locator("#steps .reading")).to_be_visible()
            expect(tab.locator("#steps .reading")).to_have_text("Machacar.")
            expect(tab.locator("#steps .source")).to_be_hidden()
            expect(tab.locator(".reading-language a:visible")).to_have_count(0)
            expect(tab.locator(".family-memories .reading")).to_have_text(
                "Verano en casa de la abuela"
            )
            tab.click("#original")
            expect(tab.locator("#steps .source")).to_be_visible()
            expect(tab.locator(".family-memories .source")).to_be_visible()
            expect(tab.locator(".family-memories .reading")).to_be_hidden()
            tab.reload()
            expect(tab.locator("#steps .source")).to_be_visible()
            tab.click(".method-link")
            tab.select_option(".locale", "de")
            expect(tab.locator("html")).to_have_attribute("lang", "de")
            expect(tab).to_have_url(url + "#recipe")
            expect(tab.locator(".missing-reading")).to_contain_text("Noch keine Übersetzung")
            fits(tab)
            requests = []
            tab.on("request", lambda r: requests.append(r.url))
            tab.click(".missing-reading #copy-recipe")
            prompt = tab.evaluate("window.copied")
            self.assertIn("from zh into de", prompt)
            facts = json.loads(prompt.splitlines()[-1])
            self.assertEqual(facts["steps"], dish.doc["steps"])
            self.assertEqual(facts["ingredients"], dish.doc["ingredients"])
            self.assertNotIn("cook", facts)
            self.assertEqual(requests, [])
            expect(tab.locator(".reading-language a")).to_have_count(0)
            tab.goto(url + "?read=en")
            expect(tab.locator("#steps .reading")).to_have_text("Smash.")
            expect(tab.locator("html")).to_have_attribute("lang", "de")
            tab.select_option(".locale", "es")
            expect(tab).to_have_url(url)
            expect(tab.locator("#steps .reading")).to_have_text("Machacar.")
            tab.click(".family-memories a.entry")
            expect(tab.locator(".memory")).to_have_text("Verano en casa de la abuela")
            tab.click(".memory-reading-toggle")
            expect(tab.locator(".memory")).to_have_text(story.text)
            tab.select_option(".locale", "en")
            expect(tab).to_have_url(base + story.get_absolute_url())
            expect(tab.locator(".memory")).to_have_text("Summer at Grandma’s")
            tab.goto(base + story.get_absolute_url() + "?read=es")
            expect(tab.locator(".memory")).to_have_text("Verano en casa de la abuela")
            tab.select_option(".locale", "de")
            expect(tab).to_have_url(base + story.get_absolute_url())
            expect(tab.locator(".memory")).to_have_text(story.text)
            login(tab)
            expect(tab.locator("html")).to_have_attribute("lang", "de")
            tab.select_option("[name=reading_language]", "es")
            fits(tab)
            tab.click("#reading-language button")
            expect(tab.locator("#reading-language select")).to_have_value("es")
            tab.goto(url)
            expect(tab.locator("#steps .reading")).to_have_text("Machacar.")
            expect(tab.locator("html")).to_have_attribute("lang", "de")
            tab.select_option(".locale", "ja")
            expect(tab.locator("html")).to_have_attribute("lang", "ja")
            expect(tab.locator("[href='/mine/account/']")).to_be_visible()
            expect(tab.locator("#steps")).to_have_text("拍碎。")
            expect(tab.locator(".family-memories .memory")).to_have_text(story.text)
            fits(tab)
            other = desktop.new_page(locale="fr-CA", viewport=dict(width=1280, height=860))
            other.set_default_timeout(5000)
            login(other)
            expect(other.locator("html")).to_have_attribute("lang", "ja")
            other.select_option(".locale", "es")
            expect(other.locator("html")).to_have_attribute("lang", "es")
            other.goto(base + "/")
            expect(other.locator(".card-title .reading")).to_have_text(dish.translations["es"][0])
            fits(other)
            other.goto(url)
            expect(other.locator("#steps .reading")).to_have_text("Machacar.")
            fits(other)
            other.click(".ingredient strong")
            other.select_option(".locale", "fr")
            expect(other.locator("#language-status")).to_contain_text("français")
            expect(other.locator(".ingredient input")).to_be_checked()
            other.goto(base + "/record/?manual=1")
            expect(other.locator("[data-page=family]")).to_be_visible()
            expect(other.locator("html")).to_have_attribute("lang", "fr")
        dish.refresh_from_db()
        self.assertEqual(dish.doc["language"], "zh")
        self.assertEqual(set(dish.translations), {"es", "en"})

    def test_search_imported_names_without_translating_steps(self):
        from pathlib import Path

        from .browser import (
            PRIVATE_SAVE,
            PUBLISH_RECIPE,
            add_test_english,
            household,
            open_pride,
            sample_cover,
        )
        from .models import CoverTranslation, CoverUsage

        raw = (Path(__file__).parent / "fixtures/chatgpt-measures.txt").read_text()
        recipe = json.loads(raw)["recipe"]
        errors = []
        with sync_playwright() as pw, pw.chromium.launch() as browser:
            owner = household(browser, self.live_server_url, errors, "recording", "zh-CN", 390)
            owner.goto(self.live_server_url + "/record/?import=1")
            owner.fill("#raw", raw)
            owner.click("button[name=import]")
            owner.fill("#id_relation", "阿姨")
            open_pride(owner)
            owner.fill("#id_pride", "我最爱的花碗！")
            owner.click('.edit-pages a[href="#notes"]')
            owner.click(PRIVATE_SAVE)
            expect(owner.locator("#release")).to_be_visible()
            visitor = browser.new_page(locale="de-DE", viewport=dict(width=1280, height=800))
            visitor.set_default_timeout(4000)
            search = self.live_server_url + "/search/?ingredient=Reis+Mais+Sesam"
            visitor.goto(search)
            expect(visitor.locator(".snapshot")).to_have_count(0)
            owner.click("#release")
            sample_cover(owner)
            owner.click('.edit-pages a[href="#notes"]')
            add_test_english(owner)
            owner.click(PUBLISH_RECIPE)
            expect(owner.locator(".party")).to_be_visible()
            visitor.goto(search)
            expect(visitor.locator(".card-title")).to_contain_text(recipe["title"])
            visitor.click(".card-title")
            expect(visitor.locator(".missing-reading")).to_be_visible()
            expect(visitor.locator("#steps li")).to_have_text(recipe["steps"])
            expect(visitor.locator(".ingredient-list")).to_contain_text("18 g")
            request = visitor.input_value("#full-request")
            self.assertIn("from zh into de", request)
            payload = json.loads(request.splitlines()[-1])
            # Personal prompts omit empty strings. The saved recipe retains them.
            self.assertEqual(
                payload["ingredients"],
                [{k: v for k, v in row.items() if v} for row in recipe["ingredients"]],
            )
            self.assertEqual(payload["steps"], recipe["steps"])
            self.assertEqual(errors, [])
        self.assertEqual(Page.objects.get(approved=True).doc["ingredients"], recipe["ingredients"])
        self.assertFalse(CoverTranslation.objects.exists())
        self.assertFalse(CoverUsage.objects.exists())
