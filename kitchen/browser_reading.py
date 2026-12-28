"""Focused recipe reading checks. Run with LOCAL_DEV=1 python manage.py test kitchen.browser_reading."""

from django.contrib.auth.models import User
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.test import Client
from playwright.sync_api import expect, sync_playwright

from .models import Book, Family, Memory, Page


def text_lines(locator):
    """Measure actual text, since a flex box may be wider than its contents."""
    return locator.evaluate("""el => {
        const range = document.createRange()
        range.selectNodeContents(el)
        return Array.from(range.getClientRects(), rect => rect.toJSON())
    }""")


class ReadingJourney(StaticLiveServerTestCase):
    def test_private_cooking_and_public_story(self):
        owner = User.objects.create_user("recorder")
        home = Family.objects.create(manager=owner, name="我家的厨房")
        book = Book.objects.create(public=True, family=home)
        doc = dict(
            title="外婆的酱油面",
            cook="外婆",
            language="zh",
            country="CN",
            region="浙江",
            pride="外婆做的面，吃过一次就忘不掉！",
            ingredients=[dict(name="鲜面", amount="一把", unit="")],
            steps=["先烧水。", "水开下面。"],
            conditions="汤锅",
            cues="面熟了。",
        )
        shared = Page.objects.create(book=book, number=1, approved=True, doc=doc)
        leftovers = dict(name="外面打包回来的剩菜", original="随机接入，种类不受原始菜品限制")
        draft = Page.objects.create(
            book=book,
            number=2,
            doc={
                **doc,
                "title": "仅自己可见",
                "festivals": ["everyday"],
                "ingredients": [leftovers, *doc["ingredients"]],
            },
        )
        story = "每次放学，外婆都在灶台前等我。\n" * 150 + "汤底也喝光。"
        Memory.objects.create(book=book, kind="story", text=story, public=True)
        Memory.objects.create(book=book, kind="story", text="PRIVATE_MEMORY")

        guest = User.objects.create_user("guest")
        other = Family.objects.create(manager=guest, name="另一家")
        home.blocked.add(other)

        def session(user):
            client = Client()
            client.force_login(user)
            return [
                dict(
                    name="sessionid",
                    value=client.cookies["sessionid"].value,
                    url=self.live_server_url,
                )
            ]

        manager, blocked = session(owner), session(guest)

        with sync_playwright() as pw, pw.webkit.launch() as browser:
            page = browser.new_page(
                viewport={"width": 320, "height": 640}, is_mobile=True, locale="zh-CN"
            )
            page.set_default_timeout(4000)
            self.assertEqual(page.goto(self.live_server_url + draft.get_absolute_url()).status, 404)
            page.goto(self.live_server_url + shared.get_absolute_url())
            expect(page.locator(".method-link")).to_be_in_viewport()
            expect(page.locator(".pride")).to_have_text(doc["pride"])
            expect(page.locator(".family-memories .memory")).to_have_text(
                story, use_inner_text=True
            )
            self.assertNotIn("PRIVATE_MEMORY", page.content())
            self.assertNotIn("仅自己可见", page.content())
            self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
            page.click(".method-link")
            expect(page.locator(".ingredient")).to_be_in_viewport()

            for language in ("en", "es", "it", "fr", "ja", "pt", "de", "ko"):
                view = browser.new_page(
                    viewport={"width": 320, "height": 640}, is_mobile=True, locale=language
                )
                view.goto(self.live_server_url + shared.get_absolute_url())
                expect(view.locator("html")).to_have_attribute("lang", language)
                expect(view.locator(".method-link")).to_be_in_viewport()
                self.assertTrue(
                    view.evaluate("document.documentElement.scrollWidth <= innerWidth"), language
                )
                view.close()
            page.context.add_cookies(manager)
            for width in (1280, 393, 320):
                with self.subTest(width=width):
                    page.set_viewport_size({"width": width, "height": 800})
                    page.goto(self.live_server_url + draft.get_absolute_url())
                    expect(page.locator("#story")).not_to_contain_text("everyday")
                    expect(page.locator("#release")).to_be_visible()
                    expect(page.locator(".family-memories")).to_contain_text("汤底也喝光。")
                    page.click(".method-link")
                    note = page.locator(".ingredient [data-original]")
                    expect(note).to_have_text(leftovers["original"])
                    expect(note).to_be_in_viewport()
                    self.assertTrue(
                        page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                    )
                    name = page.locator("#item-1")
                    expect(name).to_have_text(leftovers["name"])
                    (name_line,) = text_lines(name)
                    lines = text_lines(note)
                    self.assertTrue(lines)
                    if width == 1280 and lines[0]["top"] < name_line["bottom"]:
                        self.assertEqual(len(lines), 1)
                        self.assertGreater(lines[0]["left"], name_line["right"])
                    else:
                        for line in lines:
                            self.assertGreaterEqual(line["top"], name_line["bottom"])
                            self.assertAlmostEqual(line["left"], name_line["left"], delta=1)
                    short = page.locator("#item-2").bounding_box()
                    amount = page.locator("#item-2-amount").bounding_box()
                    self.assertLess(abs(short["y"] - amount["y"]), short["height"] / 2)
                    note.click()
                    expect(page.locator(".ingredient input").first).to_be_checked()
                    note.click()
                    expect(page.locator(".ingredient input").first).not_to_be_checked()
            page.click("#item-2-amount")
            expect(page.get_by_role("checkbox", name="鲜面 一把")).to_be_checked()
            page.click("#one-step")
            page.click("#forward-step")
            expect(page.locator("#steps li:visible")).to_have_text(doc["steps"][1])
            expect(page.locator("#after-steps,#reader,#write,#postcard")).to_have_count(0)
            page.reload()
            expect(page.get_by_role("checkbox", name="鲜面 一把")).to_be_checked()
            expect(page.locator("#step-count")).to_have_text("2 / 2")

            page.click("#release")
            page.click('.edit-pages a[href="#recipe"]')
            expect(page.locator("#id_missing_title")).to_have_value(draft.doc["title"])
            page.set_viewport_size({"width": 1280, "height": 800})
            page.goto(self.live_server_url + shared.get_absolute_url())
            page.click(".method-link")
            page.click("#one-step")
            page.click("#forward-step")
            expect(page.locator("#after-steps")).to_contain_text("补充说明或安全提醒")

            page.context.add_cookies(blocked)
            page.goto(self.live_server_url + shared.get_absolute_url())
            expect(
                page.locator("#star, a[href^='/fork/'], #after-steps, #coach-return")
            ).to_have_count(0)
            expect(page.locator("#one-step")).to_be_visible()
