"""Run with LOCAL_DEV=1 python manage.py test kitchen.browser_cover_edit."""

import os
from pathlib import Path

from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.core.cache import cache
from playwright.sync_api import expect, sync_playwright

from .browser import PRIVATE_SAVE, household
from .models import Page

FIXTURES = Path(__file__).parent / "fixtures"


class PrivateCoverEdit(StaticLiveServerTestCase):
    def test_undo_removal_keeps_private_photo(self):
        cache.clear()
        errors = []
        with sync_playwright() as pw, pw.webkit.launch() as browser:
            tab = household(browser, self.live_server_url, errors, "cover", "zh-CN", 393)
            tab.click("#bring")
            tab.fill("#raw", (FIXTURES / "chatgpt-draft.txt").read_text())
            tab.click("button[name=import]")
            tab.click('.edit-pages a[href="#recipe"]')
            tab.set_input_files("#id_image", FIXTURES / "family.jpg")
            expect(tab.locator("#cover-field .upload-preview")).to_be_visible()
            self.save_private(tab)
            widths = (393, 320, 1280)
            for width in widths:
                tab.set_viewport_size({"width": width, "height": 850})
                self.revise(tab)
                self.check_cover(tab, width)
                tab.fill("#id_missing_title", f"团圆汤 {width}")
                self.save_private(tab)
            self.revise(tab)
            self.check_replacement(tab)
        pages = list(Page.objects.order_by("number"))
        self.assertEqual(len(pages), 4)
        self.assertIsNotNone(pages[0].portrait_id)
        self.assertFalse(pages[0].portrait.memory.public)
        for page, width in zip(pages[1:], widths, strict=True):
            self.assertEqual(page.doc["title"], f"团圆汤 {width}")
            self.assertFalse(page.approved)
            self.assertEqual(page.portrait_id, pages[0].portrait_id)
        self.assertEqual(errors, [])

    def revise(self, tab):
        tab.click('.reading-edits a[href$="?revise=1"]')
        tab.click('.edit-pages a[href="#recipe"]')

    def save_private(self, tab):
        tab.click('.edit-pages a[href="#notes"]')
        expect(tab.locator("[name=use_private_cover]")).to_have_count(0)
        tab.click(PRIVATE_SAVE)
        expect(tab.locator(".reading-edits")).to_be_visible()

    def check_cover(self, tab, width):
        photo = tab.locator(".previous-cover")
        expect(photo).to_be_visible()
        photo.evaluate("img => img.decode()")
        original = photo.get_attribute("src")
        expect(tab.locator("#cover-tools, [data-original-photo]")).to_have_count(0)
        if width == 393 and (path := os.getenv("COVER_EDIT_SCREENSHOT")):
            tab.screenshot(path=path)
        title = tab.locator("#id_missing_title").bounding_box()
        caption = tab.locator(".dish-name > span:first-child")
        expect(caption).to_contain_text("菜名")
        label = caption.bounding_box()
        self.assertLessEqual(label["x"] + label["width"], title["x"])
        self.assertLess(label["y"], title["y"] + title["height"])
        self.assertLess(title["y"], label["y"] + label["height"])
        self.assertTrue(tab.evaluate("document.documentElement.scrollWidth <= innerWidth"))
        expect(tab.locator("label[for=id_image]")).to_be_visible()
        tab.click("#cover-field [data-remove]")
        expect(photo).to_be_hidden()
        expect(tab.locator("#id_remove")).to_be_checked()
        tab.click("#cover-field [data-undo]")
        expect(photo).to_be_visible()
        expect(photo).to_have_attribute("src", original)
        expect(tab.locator("#id_remove")).not_to_be_checked()

    def check_replacement(self, tab):
        photo = tab.locator(".previous-cover")
        expect(photo).to_be_visible()
        with tab.expect_file_chooser() as picker:
            tab.click("label[for=id_image]")
        picker.value.set_files(FIXTURES / "second.jpg")
        preview = tab.locator("#cover-field .upload-preview")
        expect(preview).to_be_visible()
        expect(photo).to_be_hidden()
        expect(tab.locator("#cover-field .clear-selection:not([data-remove])")).to_be_hidden()
        tab.click("#cover-field [data-remove]")
        expect(preview).to_be_hidden()
        expect(photo).to_be_hidden()
        expect(tab.locator("#id_image")).to_have_value("")
        tab.click("#cover-field [data-undo]")
        expect(preview).to_be_visible()
        expect(photo).to_be_hidden()
        self.assertEqual(tab.eval_on_selector("#id_image", "el => el.files[0].name"), "second.jpg")
