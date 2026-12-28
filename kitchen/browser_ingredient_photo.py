"""Run with LOCAL_DEV=1 python manage.py test kitchen.browser_ingredient_photo."""

from io import BytesIO
from pathlib import Path
from urllib.parse import urljoin

from django.contrib.auth.models import User
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.core.cache import cache
from django.test import Client
from PIL import Image
from playwright.sync_api import expect, sync_playwright

from . import intake, media
from .browser import PRIVATE_SAVE, PUBLISH_RECIPE, add_test_english, household, open_pride
from .models import Family, Memory, Page


def photo(color):
    data = BytesIO()
    Image.new("RGB", (480, 360), color).save(data, "JPEG")
    return {"name": "photo.jpg", "mimeType": "image/jpeg", "buffer": data.getvalue()}


class IngredientPhotos(StaticLiveServerTestCase):
    def test_touch_select_replace_and_cancel(self):
        owner = User.objects.create_user("touch")
        Family.objects.create(manager=owner, name="我家的厨房")
        client = Client()
        client.force_login(owner)
        with sync_playwright() as pw, pw.webkit.launch() as browser:
            page = browser.new_page(
                viewport={"width": 320, "height": 690},
                locale="zh-CN",
                is_mobile=True,
                has_touch=True,
            )
            page.set_default_timeout(4500)
            page.context.add_cookies(
                [
                    dict(
                        name="sessionid",
                        value=client.cookies["sessionid"].value,
                        url=self.live_server_url,
                    )
                ]
            )
            page.goto(self.live_server_url + "/record/?blank=1")
            page.click('.edit-pages a[href="#recipe"]')
            row = page.locator("#ingredient-rows .edit-row").first
            pick = row.locator(".step-picker label")
            permission = page.locator("#id_permission")

            def choose(color):
                with page.expect_file_chooser() as picker:
                    pick.tap()
                picker.value.set_files(photo(color))
                expect(row.locator("img")).to_be_visible()
                expect(permission).to_have_count(0)
                self.assert_fits(page)

            choose("red")
            page.click('.edit-pages a[href="#notes"]')
            page.tap(PRIVATE_SAVE)
            expect(row.locator("[data-key=name]")).to_be_focused()
            row.locator("[data-key=name]").fill("盐")
            original = row.locator("[data-key=original]")
            original.fill("妈妈用大拇指和食指轻轻捏起的一小撮")
            expect(original).to_have_value("妈妈用大拇指和食指轻轻捏起的一小撮")
            choose("blue")
            row.locator("[data-unpick]").tap()
            expect(row.locator("img")).to_be_hidden()
            expect(permission).to_have_count(0)
            expect(original).to_have_value("妈妈用大拇指和食指轻轻捏起的一小撮")
        self.assertFalse(Memory.objects.exists())

    def test_share_one_measure_after_deleting_a_row(self):
        with sync_playwright() as pw:
            for engine, width, lang in (("chromium", 1280, "en"), ("webkit", 320, "zh-CN")):
                with self.subTest(engine=engine), getattr(pw, engine).launch() as browser:
                    cache.clear()
                    self.journey(browser, engine, width, lang)

        for page in Page.objects.all():
            self.assertEqual([i["name"] for i in page.doc["ingredients"]], ["熟玉米粒", "芝麻"])
            self.assertCountEqual(
                Memory.objects.filter(kind="measure", ingredient_page=page).values_list(
                    "ingredient_number", "public"
                ),
                [(1, False), (2, page.approved)],
            )
            self.assertTrue(
                Memory.objects.filter(step_page=page, step_number=1, public=False).exists()
            )
        self.assertEqual(Memory.objects.filter(ingredient_page__isnull=False).count(), 8)
        self.assertEqual(Memory.objects.filter(step_page__isnull=False).count(), 4)

    def test_reloaded_revision_keeps_photos_on_their_original_rows(self):
        cache.clear()
        owner = User.objects.create_user("photo-rows")
        family = Family.objects.create(manager=owner, name="TEST", has_published=True)
        self.client.force_login(owner)
        book = family.books.create(public=True)
        fixtures = Path(__file__).parent / "fixtures"
        cover = media.fallback(family, (fixtures / "family.jpg").read_bytes(), None)
        book.memories.create(kind="photo", portrait=cover, public=True)
        doc = intake.unpack((fixtures / "chatgpt-measures.txt").read_text())
        doc.update(pride="我家的花碗", relation="阿姨")
        doc["steps"].append("盛到盘子里。")
        original = book.pages.create(number=1, approved=True, doc=doc, portrait=cover)
        expected = {}
        for slot, colors in (
            ("ingredient", ["red", "green", "blue"]),
            ("step", ["pink", "lime", "purple"]),
        ):
            for number, color in enumerate(colors, 1):
                portrait = media.fallback(family, photo(color)["buffer"], None)
                book.memories.create(
                    kind="measure" if slot == "ingredient" else "photo",
                    portrait=portrait,
                    public=slot == "ingredient",
                    **{slot + "_page": original, slot + "_number": number},
                )
                if number == 2:
                    expected[slot] = portrait.checksum

        with sync_playwright() as pw, pw.chromium.launch() as browser:
            page = browser.new_page(locale="zh-CN")
            page.set_default_timeout(5000)
            page.context.add_cookies(
                [
                    dict(
                        name="sessionid",
                        value=self.client.cookies["sessionid"].value,
                        url=self.live_server_url,
                    )
                ]
            )
            page.goto(self.live_server_url + book.get_absolute_url() + "edit/?revise=1#recipe")
            ingredient = page.locator("#ingredient-rows .edit-row")
            step = page.locator("#step-rows .edit-row")
            for group in (ingredient, step):
                group.first.locator(".erase").click()
            ingredient.first.locator("[data-prior-share]").uncheck()
            ingredient.last.locator("[data-unpick]").click()
            step.first.locator("[data-prior-share]").check()
            step.last.locator("[data-step-file]").set_input_files(photo("orange"))
            page.click("#new-step")
            step.last.locator("[data-key=step]").fill("装盘。")
            page.reload()
            expect(ingredient.first.locator("[data-key=name]")).to_have_value("熟玉米粒")
            expect(ingredient.first.locator("[data-prior-share]")).not_to_be_checked()
            expect(ingredient.last.locator("img")).to_be_hidden()
            expect(step.first.locator("[data-prior-share]")).to_be_checked()
            # A replacement must be reselected. Its old image must not return.
            expect(step.nth(1).locator("img")).to_be_hidden()
            expect(step.last.locator("img")).to_be_hidden()
            page.click('.edit-pages a[href="#notes"]')
            add_test_english(page)
            page.click(PUBLISH_RECIPE)
            page.wait_for_url("**/v/2/")

        revised = book.pages.get(number=2, approved=True)
        for slot in ("ingredient", "step"):
            saved = book.memories.get(**{slot + "_page": revised})
            self.assertEqual(getattr(saved, slot + "_number"), 1)
            self.assertEqual(saved.portrait.checksum, expected[slot])
            self.assertEqual(saved.public, slot == "step")

    def assert_fits(self, page):
        self.assertLessEqual(*page.evaluate("[document.documentElement.scrollWidth, innerWidth]"))

    def journey(self, browser, login, width, lang):
        errors = []
        owner = household(browser, self.live_server_url, errors, login, lang, width)
        owner.click("#bring")
        owner.fill("#raw", (Path(__file__).parent / "fixtures/chatgpt-measures.txt").read_text())
        owner.click("button[name=import]")
        owner.fill("#id_relation", "阿姨")
        owner.click('.edit-pages a[href="#recipe"]')
        files = owner.locator("[data-ingredient-file]")
        expect(files).to_have_count(3)
        for index, color in enumerate(["white", "red", "lime"]):
            files.nth(index).set_input_files(photo(color))
        owner.locator("[data-step-file]").first.set_input_files(photo("blue"))
        expect(owner.locator("#ingredient-rows img:visible")).to_have_count(3)
        owner.locator("#ingredient-rows .erase").first.click()
        expect(owner.locator("#ingredient-rows img:visible")).to_have_count(2)
        self.assert_fits(owner)
        open_pride(owner)
        owner.fill("#id_pride", "我最爱的花碗！")
        owner.click('.edit-pages a[href="#notes"]')
        owner.click(PRIVATE_SAVE)
        expect(owner.locator("#release")).to_be_visible()
        url = owner.url
        owner.reload()
        ingredients = owner.locator("#recipe .ingredient")
        expect(ingredients).to_have_count(2)
        expect(ingredients.first).to_contain_text("熟玉米粒")
        expect(ingredients.last).to_contain_text("芝麻")
        shots = [
            ingredients.first.locator(".ingredient-shot"),
            ingredients.last.locator(".ingredient-shot"),
            owner.locator("#step-1 .step-shot"),
        ]
        visitor = browser.new_page(locale=lang, viewport={"width": width, "height": 850})
        visitor.on("pageerror", lambda error: errors.append(str(error)))
        self.assertEqual(visitor.request.get(url).status, 404)
        paths = []
        for channel, shot in enumerate(shots):
            expect(shot).to_be_visible()
            path = shot.get_attribute("href")
            paths.append(path)
            response = owner.request.get(urljoin(url, path))
            self.assertEqual(response.status, 200)
            # Same filename, different pixels. Catch swapped uploads as well as wrong row numbers.
            with Image.open(BytesIO(response.body())) as image:
                rgb = image.convert("RGB").getpixel((0, 0))
                self.assertEqual([i for i, value in enumerate(rgb) if value > 200], [channel])
            self.assertEqual(visitor.request.get(urljoin(url, path)).status, 404)
        self.assert_fits(owner)
        owner.click("#release")
        owner.click('.edit-pages a[href="#recipe"]')
        owner.set_input_files("#id_image", Path(__file__).parent / "fixtures/family.jpg")
        choices = owner.locator("#ingredient-rows [data-prior-share]")
        expect(choices).to_have_count(2)
        expect(owner.locator("[data-prior-share]:checked")).to_have_count(0)
        expect(owner.locator("#step-rows [data-prior-share]")).to_have_count(1)
        choices.last.check()
        owner.click('.edit-pages a[href="#notes"]')
        add_test_english(owner)
        owner.click(PUBLISH_RECIPE)
        expect(owner.locator(".party")).to_be_visible()
        self.assertEqual(visitor.request.get(url).status, 404)
        visitor.goto(owner.locator(".party-close").evaluate("a=>a.href"))
        expect(visitor.locator(".ingredient-shot")).to_have_count(1)
        shared = visitor.locator(".ingredient").filter(has_text="芝麻").locator(".ingredient-shot")
        expect(shared).to_be_visible()
        expect(visitor.locator(".step-shot")).to_have_count(0)
        public = visitor.request.get(urljoin(url, shared.get_attribute("href")))
        self.assertEqual(public.status, 200)
        with Image.open(BytesIO(public.body())) as image:
            self.assertGreater(image.convert("RGB").getpixel((0, 0))[1], 200)
        for private in paths:
            self.assertNotIn(private, visitor.content())
            for suffix in ("", "?thumb=1"):
                self.assertEqual(visitor.request.get(urljoin(url, private + suffix)).status, 404)
        self.assert_fits(visitor)
        self.assertEqual(errors, [])
