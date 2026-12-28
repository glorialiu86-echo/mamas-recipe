"""Regression checks for private handwritten and imported recipes."""

import json
from pathlib import Path

from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.core.cache import cache
from django.test import override_settings
from playwright.sync_api import expect, sync_playwright

from .browser import PRIVATE_SAVE, fill_signup_code, household
from .models import Memory, Page


class PrivateEditor(StaticLiveServerTestCase):
    def setUp(self):
        cache.clear()

    def test_revise_keeps_edited_highlights_and_family_measures(self):
        data = json.loads((Path(__file__).parent / "fixtures/chatgpt-measures.txt").read_text())
        recipe = data["recipe"]
        recipe["highlights"] = recipe["steps"]
        recipe["cues"] = "米粒分开。"
        errors = []
        with sync_playwright() as pw, pw.chromium.launch() as browser:
            p = household(browser, self.live_server_url, errors, "family", "zh-CN", 320)
            p.goto(self.live_server_url + "/record/?import=1")
            p.fill("#raw", json.dumps(data, ensure_ascii=False))
            p.click("button[name=import]")
            p.click('.edit-pages a[href="#recipe"]')
            expect(p.locator('[data-doc="cues"]')).to_have_count(0)
            first, second = (p.locator("#ingredient-rows .edit-row").nth(i) for i in range(2))
            expect(first.locator("[data-key=original]")).to_be_visible()
            expect(first.locator("[data-key=amount]")).to_be_visible()
            expect(second.locator("[data-key=basis]")).to_have_value("measured")
            expect(second.locator("[data-key=amount]")).to_have_value("18")
            second.locator("[data-key=amount]").fill("19")
            expect(p.locator("[data-approve]")).to_have_count(0)
            p.click('.edit-pages a[href="#notes"]')
            expect(p.locator('[data-doc="cues"]')).to_have_value(recipe["cues"])
            p.locator("input[data-highlight]").first.fill("")
            p.click('.edit-pages a[href="#memories"]')
            p.fill("#id_pride", "我最爱的花碗！")
            p.click('.edit-pages a[href="#notes"]')
            p.click(PRIVATE_SAVE)
            p.wait_for_url("**/r/**")
            p.click('.reading-edits a[href$="?revise=1"]')
            p.click('.edit-pages a[href="#notes"]')
            expect(p.locator("input[data-highlight]")).to_have_value(recipe["steps"][-1])
            p.click('.edit-pages a[href="#memories"]')
            expect(p.locator("#id_pride")).to_have_value("我最爱的花碗！")
            p.click('.edit-pages a[href="#recipe"]')
            expect(second.locator("[data-key=amount]")).to_have_value("19")
            first.locator("[data-key=original]").fill("小花碗一碗")
            self.assertTrue(p.evaluate("document.documentElement.scrollWidth <= innerWidth"))
            p.click('.edit-pages a[href="#notes"]')
            p.click(PRIVATE_SAVE)
            expect(p.locator("#recipe")).to_contain_text("小花碗一碗")
            self.assertEqual(browser.new_page().request.get(p.url).status, 404)
        old = Page.objects.get(number=1)
        self.assertEqual(old.doc["highlights"], [recipe["steps"][-1]])
        new = old.book.pages.get(number=2)
        self.assertEqual(new.doc["cues"], recipe["cues"])
        self.assertEqual(new.doc["highlights"], old.doc["highlights"])
        self.assertEqual(old.doc["ingredients"][0], recipe["ingredients"][0])
        self.assertEqual(new.doc["ingredients"][1], {**recipe["ingredients"][1], "amount": "19"})
        self.assertEqual(old.doc["pride"], "我最爱的花碗！")
        self.assertEqual(errors, [])

    def open_memories(self, p):
        p.click("#next-page")
        expect(p.locator("[data-page=recipe] #cover-field")).to_be_visible()
        expect(p.locator('[data-doc="cues"]')).to_have_count(0)
        expect(p.locator("#id_image")).not_to_have_attribute("multiple", "")
        p.click("#next-page")
        expect(p.locator("[data-page=memories] [name=photos]")).to_have_attribute("multiple", "")

    def test_one_story_one_visibility_choice(self):
        errors = []
        with sync_playwright() as pw, pw.webkit.launch() as browser:
            p = household(browser, self.live_server_url, errors, "one-story", "zh-CN", 375)
            p.click("#handwrite")
            self.open_memories(p)
            choice = p.locator('#edit-memories input[type="checkbox"]')
            expect(choice).to_have_count(1)
            expect(choice).to_be_checked()
            choice.uncheck()
            p.click("#next-page")
            expect(p.locator("#translation-page")).to_be_hidden()
            expect(p.locator(PRIVATE_SAVE)).to_be_visible()
            p.click("#previous-page")
            expect(choice).not_to_be_checked()
            p.goto(self.live_server_url + "/record/")
            p.click("#bring")
            entries = [dict(kind="first", text="第一段"), dict(kind="why", text="第二段")]
            p.fill("#raw", json.dumps({"recipe": {"title": "饭", "memories": entries}}))
            p.click("button[name=import]")
            self.open_memories(p)
            story = p.locator("#edit-memories textarea")
            choice = p.locator('#edit-memories input[type="checkbox"]')
            expect(story).to_have_value("第一段\n\n第二段")
            expect(choice).to_have_count(1)
            expect(choice).to_be_checked()
            p.set_input_files("[name=photos]", Path(__file__).parent / "fixtures/family.jpg")
            p.click('.edit-pages a[href="#notes"]')
            p.click(PRIVATE_SAVE)
            p.click(".reading-edits a")
            self.open_memories(p)
            expect(story).to_have_value("第一段\n\n第二段")
            expect(choice).to_have_count(1)
            expect(choice).to_be_checked()
            story.fill("两段合起来。")
            p.click('.edit-pages a[href="#notes"]')
            p.click(PRIVATE_SAVE)
            expect(p.locator(".family-memories .memory")).to_have_text("两段合起来。")
        self.assertEqual(Memory.objects.get(portrait=None).text, "两段合起来。")
        self.assertEqual(errors, [])

    def test_only_explicitly_publish_saved_private_memories(self):
        from .browser import PUBLISH_RECIPE, add_test_english, sample_cover

        errors = []
        fixtures = Path(__file__).parent / "fixtures"
        with sync_playwright() as pw, pw.webkit.launch() as browser:
            for share in (True, False):
                p = household(
                    browser, self.live_server_url, errors, f"saved-{int(share)}", "zh-CN", 375
                )
                p.click("#bring")
                p.fill("#raw", (fixtures / "chatgpt-measures.txt").read_text())
                p.click("button[name=import]")
                p.fill("#id_relation", "阿姨")
                sample_cover(p)
                p.click('.edit-pages a[href="#memories"]')
                p.fill("#id_pride", "爸爸的花碗！")
                p.fill("#memory-rows textarea", f"花碗 {int(share)}")
                p.set_input_files("[name=photos]", fixtures / "family.jpg")
                p.click('.edit-pages a[href="#notes"]')
                p.click(PRIVATE_SAVE)
                p.click(".reading-edits a")
                p.click('.edit-pages a[href="#memories"]')
                choice = p.locator("[name=publish_memories]")
                expect(choice).to_be_checked()
                items = p.locator("[data-memory]")
                expect(items).to_have_count(2)
                visitor = browser.new_page()
                urls = [
                    self.live_server_url
                    + "/memory/"
                    + item.get_attribute("data-memory").split(":")[0]
                    + "/"
                    for item in items.all()
                ]
                for url in urls:
                    self.assertEqual(visitor.request.get(url).status, 404)
                management = p.locator('#edit-memories a[href$="/memories/"]').get_attribute("href")
                if not share:
                    choice.uncheck()
                p.click('.edit-pages a[href="#notes"]')
                add_test_english(p)
                p.click(PUBLISH_RECIPE)
                p.click(".party-close")
                p.wait_for_url("**/v/*/")
                self.assertEqual(visitor.request.get(p.url).status, 200)
                for url in urls:
                    self.assertEqual(visitor.request.get(url).status, 404)
                p.goto(self.live_server_url + management)
                for url in urls:
                    path = url.removeprefix(self.live_server_url)
                    if share:
                        p.locator(f'form[action="{path}change/"] button[value=publish]').click()
                    self.assertEqual(visitor.request.get(url).status, 200 if share else 404)
                p.context.close()
        self.assertEqual(errors, [])

    def test_clear_story_and_remove_photo_only_on_save(self):
        errors = []
        with sync_playwright() as pw, pw.webkit.launch() as browser:
            p = household(browser, self.live_server_url, errors, "clear", "zh-CN", 375)
            p.click("#handwrite")
            p.fill("#id_missing_cook", "外婆")
            self.open_memories(p)
            p.fill("[data-key=text]", "外婆说，先吃饭。")
            p.set_input_files("[name=photos]", Path(__file__).parent / "fixtures/family.jpg")
            p.click('.edit-pages a[href="#notes"]')
            p.click(PRIVATE_SAVE)
            p.wait_for_selector(".reading-edits a")
            first = p.url
            p.click(".reading-edits a")
            self.open_memories(p)
            expect(p.locator("[data-delete]")).to_have_count(0)
            p.fill("[data-story]", "")
            p.click("[data-remove-photo]")
            p.goto(first)
            expect(p.locator(".family-memories .memory")).to_have_text("外婆说，先吃饭。")
            expect(p.locator(".family-memories img")).to_be_visible()
            p.click(".reading-edits a")
            self.open_memories(p)
            # The local draft restores unsaved removals without changing the saved page.
            expect(p.locator("[data-story]")).to_have_value("")
            expect(p.locator("[data-restore-photo]")).to_be_visible()
            p.click("[data-restore-photo]")
            p.click("#next-page")
            p.click("#previous-page")
            expect(p.locator("[data-story]")).to_have_value("")
            p.click('.edit-pages a[href="#notes"]')
            p.click(PRIVATE_SAVE)
            p.wait_for_selector(".reading-edits a")
            expect(p.locator(".family-memories .memory")).to_have_count(0)
            expect(p.locator(".family-memories img")).to_be_visible()
            p.click(".reading-edits a")
            self.open_memories(p)
            expect(p.locator("[data-key=text]")).to_have_value("")
            p.click("[data-remove-photo]")
            p.click('.edit-pages a[href="#notes"]')
            p.click(PRIVATE_SAVE)
            p.wait_for_selector(".reading-edits a")
            expect(p.locator(".family-memories")).to_have_count(0)
        self.assertFalse(Memory.objects.exists())
        self.assertEqual(errors, [])

    def test_handwritten_memory_without_cooking_details(self):
        errors = []
        with sync_playwright() as pw, pw.webkit.launch() as browser:
            p = household(browser, self.live_server_url, errors, "memory", "zh-CN", 320)
            p.click("#handwrite")
            expect(p.locator(".author-reimport")).to_have_count(0)
            p.click('.edit-pages a[href="#memories"]')
            p.fill("[data-key=text]", "外婆说，先吃饭。")
            expect(p.locator("#edit-memories summary")).to_have_count(0)
            expect(p.locator("#edit-memories [name=publish_memories]")).to_be_checked()
            expect(p.locator("#new-memory")).to_have_count(0)
            p.fill("[data-key=text]", "外婆说，先吃饭。\n\n第一次回家")
            p.click('.edit-pages a[href="#notes"]')
            p.click(PRIVATE_SAVE)
            p.wait_for_url("**/r/**")
        self.assertEqual(Page.objects.get().doc["ingredients"], [])
        self.assertCountEqual(
            Memory.objects.filter(public=False).values_list("text", flat=True),
            ["外婆说，先吃饭。\n\n第一次回家"],
        )
        self.assertEqual(errors, [])

    @override_settings(LEGACY_GUEST_PREVIEW=True)
    def test_guest_measure_preview_on_narrow_screens(self):
        from .locales import LANGUAGES

        data = (Path(__file__).parent / "fixtures/chatgpt-measures.txt").read_text()
        with sync_playwright() as pw, pw.chromium.launch() as browser:
            for lang, _ in LANGUAGES:
                with self.subTest(lang=lang):
                    p = browser.new_page(locale=lang, viewport={"width": 320, "height": 720})
                    p.set_default_timeout(3500)
                    p.goto(self.live_server_url + "/start/?import=1")
                    p.fill("#raw", data)
                    p.click("button[name=import]")
                    p.click('.edit-pages a[href="#recipe"]')
                    expect(p.locator("[data-key=original]").first).to_be_visible()
                    self.assertTrue(
                        p.evaluate("document.documentElement.scrollWidth <= innerWidth")
                    )
                    p.close()
            p = browser.new_page(java_script_enabled=False)
            p.goto(self.live_server_url + "/start/?import=1")
            p.fill("#raw", data)
            p.click("button[name=import]")
            expect(p.locator("#readback")).to_be_visible()
            expect(p.locator("#readback")).to_contain_text("抓一小把")
            expect(p.locator("#readback")).to_contain_text("18 g")
            expect(p.locator("#guest-access")).to_be_visible()

    def test_sign_in_before_handwriting_a_family_story(self):
        import secrets

        story = "妈妈说，花碗要留给我。"
        with sync_playwright() as pw, pw.webkit.launch() as browser:
            p = browser.new_page(
                locale="zh-CN", viewport={"width": 320, "height": 760}, is_mobile=True
            )
            p.set_default_timeout(4500)
            p.goto(self.live_server_url + "/start/")
            expect(p.locator("#handwrite")).to_have_count(0)
            p.click('a[href^="/signup/"]')
            password = secrets.token_urlsafe(20)
            for name, value in dict(
                username="recorder@example.com",
                password1=password,
                password2=password,
                family="花碗",
            ).items():
                p.fill("#id_" + name, value)
            p.select_option("#id_country", "CN")
            fill_signup_code(p)
            p.check("#id_authority")
            p.click("form:has(#id_family) button:not([type=button])")
            p.click("#handwrite")
            expect(p.locator(".author-review > small")).to_have_count(0)
            expect(p.locator(".author-heading:visible")).to_have_text("记录菜谱")
            p.click('.edit-pages a[href="#memories"]')
            p.fill("[data-key=text]", story)
            p.click('.edit-pages a[href="#notes"]')
            p.click(PRIVATE_SAVE)
            p.wait_for_url("**/r/**")
            self.assertEqual(browser.new_page().request.get(p.url).status, 404)
        self.assertEqual(Memory.objects.get().text, story)
        self.assertFalse(Memory.objects.get().public)
