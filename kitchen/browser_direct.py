"""Loopback regression only. Never counts as a mainland or WeChat field run."""

import re
import secrets
from pathlib import Path

from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.core.cache import cache
from playwright.sync_api import expect, sync_playwright

from .tests import sample_image


class SameOriginJourney(StaticLiveServerTestCase):
    def test_chromium(self):
        self.journey("chromium")

    def test_webkit(self):
        self.journey("webkit")

    def journey(self, engine):
        cache.clear()
        base = self.live_server_url
        external = []
        errors = []

        def guard(route):
            external.append(route.request.resource_type)
            route.abort()

        with sync_playwright() as tool:
            browser = getattr(tool, engine).launch()

            def mobile():
                context = browser.new_context(
                    locale="zh-CN",
                    is_mobile=True,
                    has_touch=True,
                    service_workers="block",
                    viewport={"width": 390, "height": 844},
                )
                # Leave local multipart bodies and blob previews to the browser.
                context.route(re.compile(r"^(?!" + re.escape(base) + r"/)https?://"), guard)
                context.add_init_script("""
                    for (const k of ['share','clipboard'])
                        Object.defineProperty(navigator,k,{value:undefined});
                """)
                page = context.new_page()
                page.set_default_timeout(6000)
                page.on("pageerror", lambda e: errors.append(str(e)))
                return page

            def photo(page):
                img = page.locator(".full-photo img")
                expect(img).to_be_visible()
                self.assertTrue(img.evaluate("async i=>{await i.decode();return i.naturalWidth>0}"))
                return img.evaluate("i=>i.src")

            a = mobile()
            self.assertEqual(a.goto(base + "/").status, 200)
            a.goto(base + "/signup/")
            password = secrets.token_urlsafe(24)
            for key, value in dict(
                username="fieldtest", password1=password, password2=password, family="TEST"
            ).items():
                field = a.locator("#id_" + key)
                field.focus()
                expect(field).to_be_focused()
                field.fill(value)
                expect(field).to_have_value(value)
                field.blur()
            a.check("#id_authority")
            a.locator("form:has(#id_family) button").tap()
            expect(a).to_have_url(base + "/record/")
            draft = Path(__file__).parent / "fixtures/direct.txt"
            a.fill("#raw", draft.read_text(encoding="utf-8"))
            a.tap("button[name=import]")
            a.fill("#id_pride", "测试家庭的手写宣言")
            a.set_input_files(
                "#id_image",
                {"name": "test.jpg", "mimeType": "image/jpeg", "buffer": sample_image().read()},
            )
            expect(a.locator(".upload-preview")).to_be_visible()
            a.check("#id_permission")
            # Distinguish the reservation and JPEG submission from the final
            # form navigation. Never log keys, form data or photo bytes.
            uploads = []

            def track(response):
                if response.url == base + "/photos/upload/":
                    uploads.append(response.status)

            a.on("response", track)
            a.locator("form:has(#id_pride) button").last.tap()
            expect(a.locator("form:has(#id_pride)")).to_have_count(0)
            self.assertEqual(uploads, [200, 200])
            photo(a)
            guest = mobile()
            self.assertEqual(guest.goto(a.url).status, 404)
            a.check("input[name=consent]")
            a.tap("button[value=publish]")
            book = a.url
            a.click('a[href$="/memories/"]')
            a.click("button[value=preview]")
            a.check("input[name=consent]")
            a.click("button[value=publish]")
            a.goto(book)
            a.tap(".postcard .share")
            link = a.locator(".card-status input").input_value()
            self.assertTrue(link.startswith(base + "/r/"))
            a.tap(".make-card")
            expect(a.locator(".card-output img")).to_be_visible()
            self.assertEqual(guest.goto(base + "/").status, 200)
            expect(guest.locator("body")).to_contain_text("测试家庭的手写宣言")
            self.assertEqual(guest.goto(link).status, 200)
            picture = photo(guest)
            a.tap("button[value=withdraw]")
            expect(a.locator("button[value=publish]")).to_be_visible()
            for path in [link, picture]:
                self.assertEqual(guest.goto(path).status, 404)
            browser.close()
        self.assertEqual(external, [])
        self.assertEqual(errors, [])
