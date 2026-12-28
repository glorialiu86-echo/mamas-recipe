"""Run explicitly with LOCAL_DEV=1 python manage.py test kitchen.browser_archive."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from django.conf import settings
from django.contrib.auth.models import User
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from PIL import Image
from playwright.sync_api import expect, sync_playwright

from . import media
from .models import Book, Family, Page
from .tests import sample_image


class ArchiveJourney(StaticLiveServerTestCase):
    def test_chromium(self):
        self.download_and_read_offline("chromium")

    def test_webkit(self):
        self.download_and_read_offline("webkit")

    def download_and_read_offline(self, engine):
        owner = User.objects.create_user("private-login")
        home = Family.objects.create(manager=owner, name="小满家的厨房")
        book = Book.objects.create(family=home)
        doc = dict(
            title="外婆的番茄面",
            cook="外婆",
            language="zh",
            country="CN",
            region="浙江",
            pride="外婆把夏天装进了这碗面。",
            ingredients=[dict(name="番茄", amount="两", unit="个")],
            steps=["把番茄炒出汁。", "加水煮开，放入面条。"],
            cues="汤色红亮。",
            conditions="汤锅",
        )
        old_title = "放学后的那碗面"
        Page.objects.create(book=book, number=1, doc={**doc, "title": old_title})
        story = "外婆总把最红的番茄留给我。"
        book.memories.create(kind="story", text=story)
        # The kitchen illustration is larger than a thumbnail. Use a distinct warm variant.
        with Image.open(settings.BASE_DIR / "static/share.jpg") as picture:
            source = media.encode(picture.crop((0, 70, 660, 560)), "base")
            warm = media.encode(picture.crop((60, 148, 620, 525)), "warm")
        photo = media.fallback(home, source, warm)
        book.memories.create(kind="photo", portrait=photo)
        Page.objects.create(book=book, number=2, doc=doc, portrait=photo)
        with media.local().open(media.path(photo.key, "base")) as file:
            original = file.read()
        with media.local().open(media.path(photo.key, "warm")) as file:
            filtered = file.read()

        other = Family.objects.create(manager=User.objects.create_user("guest"), name="邻居家")
        foreign = Book.objects.create(family=other)
        foreign.memories.create(kind="story", text="PRIVATE_NEIGHBOR_STORY")
        foreign.memories.create(
            kind="photo", portrait=media.fallback(other, sample_image().read(), None)
        )
        Page.objects.create(book=foreign, number=1, doc={**doc, "title": "PRIVATE_NEIGHBOR_DISH"})
        home.stars.add(foreign)
        self.client.force_login(owner)
        cookie = dict(
            name="sessionid", value=self.client.cookies["sessionid"].value, url=self.live_server_url
        )
        with (
            TemporaryDirectory() as folder,
            sync_playwright() as pw,
            getattr(pw, engine).launch() as browser,
        ):
            page = browser.new_page(locale="zh-CN", viewport={"width": 390, "height": 844})
            page.set_default_timeout(5000)
            page.context.add_cookies([cookie])
            page.goto(self.live_server_url + "/mine/")
            page.click(".account-link")
            page.click('.account-menu a[href="/mine/settings/"]')
            expect(page.locator("#archive")).to_contain_text("含私藏内容")
            with (
                page.expect_download() as download,
                page.expect_request("**/mine/archive/") as request,
            ):
                page.get_by_role("button", name="下载家庭档案").click()
            self.assertEqual(request.value.method, "POST")
            self.assertTrue(download.value.suggested_filename.endswith(".zip"))
            root = Path(folder) / "我家的 食谱"
            with ZipFile(download.value.path()) as archive:
                archive.extractall(root)
            page.context.close()
            files = [f.read_bytes() for f in (root / "media").rglob("*") if f.is_file()]
            self.assertCountEqual(files, [original, filtered])
            data = json.loads((root / "archive.json").read_bytes())
            for content in (
                json.dumps(data, ensure_ascii=False),
                (root / "family.txt").read_text(),
                (root / "index.html").read_text(),
            ):
                for value in (doc["title"], old_title, story, doc["pride"], doc["steps"][0]):
                    self.assertIn(value, content)
                for secret in ("PRIVATE_NEIGHBOR", owner.username, photo.key):
                    self.assertNotIn(secret, content)

            # A fresh reader has no session, server cache or network access.
            reader = browser.new_page(offline=True, locale="zh-CN")
            external = []
            reader.on(
                "request",
                lambda req: external.append(req.url) if not req.url.startswith("file:") else None,
            )
            reader.goto((root / "index.html").as_uri())
            for text in (doc["title"], old_title, story):
                expect(reader.locator("body")).to_contain_text(text, use_inner_text=True)
            for width in (1200, 320):
                reader.set_viewport_size({"width": width, "height": 820})
                self.assertTrue(
                    reader.evaluate("document.documentElement.scrollWidth <= innerWidth")
                )
                images = reader.locator("img")
                expect(images).to_have_count(2)
                for index, size in enumerate((560, 660)):
                    expect(images.nth(index)).to_be_visible()
                    expect(images.nth(index)).to_have_js_property("naturalWidth", size)
            self.assertEqual(external, [])
