"""An empty album opens the AI interview without creating a recipe."""

from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.core.cache import cache
from playwright.sync_api import expect, sync_playwright

from .browser import (
    PRIVATE_SAVE,
    PUBLISH_RECIPE,
    add_test_english,
    household,
    open_pride,
    sample_cover,
)
from .models import Page


class FirstDish(StaticLiveServerTestCase):
    def test_record_from_album_and_return(self):
        cache.clear()
        errors = []
        with sync_playwright() as pw:
            for engine, width in ((pw.webkit, 320), (pw.chromium, 1280)):
                with self.subTest(width=width), engine.launch() as browser:
                    tab = household(
                        browser, self.live_server_url, errors, f"first{width}", "zh-CN", width
                    )
                    tab.click(".account-link")
                    tab.click('.account-menu a[href="/mine/"]')
                    expect(tab.locator("main form, main details, .album-links")).to_have_count(0)
                    expect(tab.locator('a[href="/record/"]')).to_have_text("记录第一道菜")
                    tab.click(".account-link")
                    for path in ("/mine/stars/", "/inbox/", "/mine/settings/"):
                        expect(tab.locator(f'.account-menu a[href="{path}"]')).to_be_visible()
                    tab.click('.account-menu a[href="/mine/settings/"]')
                    expect(tab.locator("main details:not(.recorder-help)")).to_have_count(0)
                    expect(tab.locator("#recorder details:not([open])")).to_have_count(3)
                    expect(tab.locator("#reading-language select")).to_be_visible()
                    expect(tab.locator("#archive button")).to_be_visible()
                    expect(tab.locator("#preferences input[name=ingredients]")).to_be_visible()
                    tab.click(".account-link")
                    tab.click('.account-menu a[href="/mine/"]')
                    tab.locator('main a[href="/record/"]').click()
                    expect(tab.locator("#handwrite")).to_be_visible()
                    expect(tab.locator("#bring")).to_be_visible()
                    expect(tab).to_have_url(self.live_server_url + "/record/")
                    hint = tab.locator(".write-instead")
                    expect(hint).to_have_text("喜欢自己动笔？ 自己写菜谱")
                    expect(hint).to_have_css("text-align", "center")
                    expect(hint).to_have_css("font-size", "14px")
                    expect(tab.locator("#handwrite")).to_have_css("font-size", "14px")
                    expect(tab.locator("#handwrite.btn")).to_have_count(0)
                    expect(tab.locator("#export-copy")).to_be_visible()
                    tab.click("#handwrite")
                    expect(tab).to_have_url(self.live_server_url + "/record/?blank=1")
                    expect(tab.locator("#save")).to_be_attached()
                    tab.go_back()
                    expect(tab.locator("#interview-copy")).to_be_visible()
                    tab.goto(self.live_server_url + "/start/#export-copy")
                    expect(tab.locator("#export-copy")).to_be_visible()
                    tab.click("#bring")
                    expect(tab.locator("#raw")).to_be_visible()
                    self.assertTrue(
                        tab.evaluate("document.documentElement.scrollWidth<=innerWidth")
                    )
        self.assertEqual(errors, [])
        self.assertEqual(Page.objects.count(), 0)

    def test_record_continue_and_adapt_in_each_language(self):
        """Replay an interview export, without calling an external AI or sharing real family data."""
        import json
        from pathlib import Path

        from .locales import LANGUAGES

        photo = Path(__file__).resolve().parent.parent / "kitchen/fixtures/family.jpg"
        story = "爸爸还拿卡尺量了一个饺子，笑说今天按个头排队。"
        recipe = dict(
            title="速冻饺子",
            cook="爸爸",
            country="CN",
            region="浙江",
            language="zh",
            ingredients=[dict(name="速冻饺子", amount="", unit="", original="一盘")],
            steps=["按包装煮好，装进白盘子。"],
        )
        base = self.live_server_url
        errors = []

        def copied(page, key):
            page.click(f'[data-copy-prompt="{key}-text"]')
            text = page.evaluate("navigator.clipboard.readText()")
            self.assertEqual(text, page.input_value(f"#{key}-text"))
            self.assertNotRegex(text, "先征得同意|先确认家人同意|Ask for consent|asking permission")
            return text

        def start(login):
            page = household(browser, base, errors, login, lang, 375)
            page.context.grant_permissions(["clipboard-read", "clipboard-write"])
            expect(page.locator("html")).to_have_attribute("lang", code)
            return page

        def enter(page, data):
            page.click("#bring")
            page.fill("#raw", json.dumps(data, ensure_ascii=False))
            page.click("button[name=import]")
            expect(page.locator("[data-page=family]")).to_be_visible()
            expect(page.locator("[name=permission], [name=consent], [data-approve]")).to_have_count(
                0
            )

        def save_and_read(page, title, share_recipe, share_memories, *, with_pride=True):
            page.fill("#id_relation", page.input_value("[data-doc=cook]"))
            page.click('.edit-pages a[href="#recipe"]')
            page.fill("[data-doc=title]", title)
            page.set_input_files("#id_image", photo)
            expect(page.locator(".upload-preview")).to_be_visible()
            open_pride(page)
            expect(page.locator("#memory-rows textarea")).to_have_value(story)
            if with_pride:
                page.fill("#id_pride", "我就爱这样摆的饺子！")
            expect(page.locator("input[name=publish_recipe]")).to_have_count(0)
            expect(page.locator(PRIVATE_SAVE)).to_be_hidden()
            expect(page.locator(PUBLISH_RECIPE)).to_be_hidden()
            memory_choice = page.locator("[name=publish_memories]")
            expect(memory_choice).to_be_visible()
            expect(memory_choice).to_be_checked()
            if share_recipe and not share_memories:
                memory_choice.uncheck()
            if not with_pride:
                page.click('.edit-pages a[href="#notes"]')
                page.click(PUBLISH_RECIPE)
                expect(page.locator("#id_pride")).to_be_focused()
                expect(page.locator("#memory-rows textarea")).to_have_value(story)
            page.click('.edit-pages a[href="#notes"]')
            if share_recipe:
                add_test_english(page)
            page.click(PUBLISH_RECIPE if share_recipe else PRIVATE_SAVE)
            if share_recipe:
                page.click(".party-close")
            expect(page.locator("#dish")).to_contain_text(title)
            url = page.url
            if share_recipe:
                expect(page.locator("[value=publish]")).to_have_count(0)
                self.assertEqual(visitor.goto(url).status, 200)
                expect(visitor.locator("#dish")).to_contain_text(title)
                expect(visitor.locator(".full-photo img")).to_be_visible()
                if share_memories:
                    expect(visitor.locator(".family-memories")).to_contain_text(story)
                else:
                    self.assertNotIn(story, visitor.content())
            else:
                self.assertEqual(visitor.request.get(url).status, 404)
            expect(page.locator('.reading-edits a[href*="/edit/"]')).to_have_count(1)
            expect(page.locator('.reading-edits a[href$="/delete/"]')).to_have_count(1)
            expect(
                page.locator(
                    "#copy, #original-text, a[href$='/memories/'], a[href$='/export/'], a[href*='interview=1']"
                )
            ).to_have_count(0)
            # Check older memory links remain private even when reached directly.
            page.goto(url.split("/v/")[0] + "/memories/")
            entries = page.locator(".reel article")
            expect(entries.filter(has_text=story)).to_be_visible()
            expect(entries.locator("img")).to_be_visible()
            expect(entries.locator("[value=hide]")).to_have_count(
                int(share_memories) + int(share_recipe)
            )
            if not share_recipe:
                expect(
                    page.locator("[name=publish_memories], [value=publish], [value=preview]")
                ).to_have_count(0)
            for article in (
                entries.filter(has_text=story),
                entries.filter(has=page.locator("img")),
            ):
                action = base + article.locator("form").get_attribute("action")
                memory_url = action.removesuffix("change/")
                result = visitor.request.get(memory_url)
                visible = share_recipe if article.locator("img").count() else share_memories
                self.assertEqual(result.status, 200 if visible else 404)
                if article.locator("img").count():
                    image_url = article.locator("img").evaluate("image => image.src")
                    self.assertEqual(visitor.request.get(image_url).status, result.status)
                elif share_memories:
                    self.assertIn(story, result.text())
            return url

        with sync_playwright() as pw, pw.chromium.launch() as browser:
            visitor = browser.new_page()
            for code, _ in LANGUAGES:
                with self.subTest(code=code):
                    cache.clear()
                    lang = "zh-CN" if code == "zh-hans" else code
                    owner = start(f"home-{code}")
                    self.assertIn("整理菜谱" if code == "zh-hans" else "/start/#export-copy", copied(owner, "interview"))
                    self.assertIn('"ingredients"', copied(owner, "export"))
                    data = dict(format="mama/1", recipe=recipe.copy())
                    data["recipe"]["memories"] = [dict(kind="story", text=story)]
                    enter(owner, data)
                    url = save_and_read(owner, "爸爸的速冻饺子", True, True)
                    owner.goto(url)
                    owner.goto(url.split("/v/")[0] + "/edit/?interview=1")
                    owner.locator(".follow-up summary").first.click()
                    follow = copied(owner, "follow")
                    self.assertIn("爸爸的速冻饺子", follow)
                    self.assertNotIn(story, follow)
                    update = dict(
                        recipe=dict(recipe, title="爸爸的速冻饺子", cues="白盘子里摆一圈")
                    )
                    enter(owner, update)
                    owner.click('.edit-pages a[href="#notes"]')
                    owner.click(PRIVATE_SAVE)
                    expect(owner.locator("#recipe")).to_contain_text("白盘子里摆一圈")
                    other = start(f"other-{code}")
                    other.goto(url)
                    other.click('a[href^="/fork/"]')
                    reference = copied(other, "interview")
                    self.assertIn("速冻饺子", reference)
                    self.assertNotIn(story, reference)
                    data["recipe"].update(cook="小姨")
                    enter(other, data)
                    private = save_and_read(other, "我家的饺子", False, False)
                    other.goto(private)
                    expect(other.locator(".credit a")).to_be_visible()
                    other.goto(base + "/record/")
                    enter(other, data)
                    save_and_read(other, "只公开做法", True, False)
                    if code == "zh-hans":
                        owner.goto(base + "/record/")
                        enter(owner, data)
                        save_and_read(owner, "没写宣言", False, False, with_pride=False)
                    owner.context.close()
                    other.context.close()
        self.assertEqual(errors, [])
        self.assertEqual(Page.objects.count(), 4 * len(LANGUAGES) + 1)

    def test_withdraw_recipe_closes_story_and_photo_links(self):
        from pathlib import Path

        cache.clear()
        errors = []
        with sync_playwright() as pw, pw.webkit.launch() as browser:
            owner = household(browser, self.live_server_url, errors, "sharing-home", "zh-CN", 375)
            visitor = browser.new_page()
            owner.click("#bring")
            owner.fill(
                "#raw", (Path(__file__).parent / "fixtures/chatgpt-measures.txt").read_text()
            )
            owner.click("button[name=import]")
            owner.fill("#id_relation", "阿姨")
            sample_cover(owner)
            open_pride(owner)
            owner.fill("#id_pride", "爸爸的花碗！")
            owner.click('.edit-pages a[href="#notes"]')
            add_test_english(owner)
            owner.click(PUBLISH_RECIPE)
            owner.click(".party-close")
            recipe_url = owner.url
            self.assertEqual(visitor.goto(recipe_url).status, 200)
            owner.goto(recipe_url.split("/v/")[0] + "/memories/")
            album_url = owner.url
            owner.click(".write-memory summary")
            form = owner.locator(".write-memory form")
            expect(form.locator("[name=publish_memories]")).to_be_checked()
            form.locator("textarea").fill("饺子按个头排队")
            form.locator("[name=photos]").set_input_files(
                Path(__file__).resolve().parent.parent / "static/story/calipers.small.jpeg"
            )
            form.locator(":scope > button").click()
            items = owner.locator(".reel article")
            expect(items.locator("[value=hide]")).to_have_count(3)
            img = items.locator("img").first.evaluate("img => img.src")
            self.assertEqual(visitor.request.get(img).status, 200)
            story = items.filter(has_text="饺子按个头排队")
            shared = story.locator("form a").evaluate("a => a.href")
            visitor.goto(shared)
            expect(visitor.locator(".memory")).to_have_text("饺子按个头排队")
            photo = (
                items.filter(has=owner.locator("img"))
                .first.locator("form a")
                .evaluate("a => a.href")
            )
            self.assertEqual(visitor.request.get(photo).status, 200)
            owner.goto(recipe_url)
            owner.click("button[value=withdraw]")
            expect(owner.locator("#release")).to_be_visible()
            for address in (recipe_url, photo, shared, img):
                self.assertEqual(visitor.request.get(address).status, 404, address)
            owner.goto(album_url)
            expect(items).to_have_count(3)
            expect(
                owner.locator(
                    "[name=publish_memories], [value=publish], [value=preview], [value=hide]"
                )
            ).to_have_count(0)
            expect(items.locator("img")).to_have_count(2)
            expect(story).to_be_visible()
            owner.goto(recipe_url)
            owner.click("#release")
            owner.click('.edit-pages a[href="#recipe"]')
            expect(owner.locator("[name=use_private_cover]")).to_have_count(0)
            owner.click('.edit-pages a[href="#notes"]')
            add_test_english(owner)
            owner.click(PUBLISH_RECIPE)
            expect(owner.locator("[value=withdraw]")).to_be_visible()
            self.assertEqual(visitor.request.get(owner.url).status, 200)
            self.assertEqual(visitor.request.get(recipe_url).status, 404)
            for address in (photo, shared, img):
                self.assertEqual(visitor.request.get(address).status, 404)
        self.assertEqual(errors, [])
