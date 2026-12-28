"""Run explicitly with LOCAL_DEV=1 python manage.py test kitchen.browser."""

import json
import secrets

from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.core.cache import cache
from django.test import override_settings
from PIL import Image
from playwright.sync_api import expect, sync_playwright

from .models import Book, Note, Page
from .test_guest import signup_code_from_mail
from .tests import sample_image

PRIVATE_SAVE = "#save button[name=publish_recipe][value=private]"
PUBLISH_RECIPE = "#save button[name=publish_recipe][value=on]"


def poster_image(page, selector="#poster"):
    import base64
    import io

    image = page.locator(selector)
    expect(image).to_be_visible(timeout=10000)
    src = image.get_attribute("src")
    prefix = "data:image/png;base64,"
    assert src.startswith(prefix)
    return Image.open(io.BytesIO(base64.b64decode(src[len(prefix):], validate=True)))


def numbered_translation(code, texts):
    return "\n".join(f"[{code}:{i}] {text}" for i, text in enumerate(texts, 1))


def add_test_english(page):
    """Simulate an English reply for tests focused on other publication features."""
    page.click(PUBLISH_RECIPE)
    expect(page.locator("#translation-page")).to_be_visible()
    if not page.locator("[data-copy-language=en]").is_visible():
        return
    page.click("[data-copy-language=en]")
    field = page.locator("[data-copy-language=en]").get_attribute("data-copy-prompt")
    request = page.input_value("#" + field)
    page.fill("[data-reply-language=en]", request[request.index("\n[en:1] ") + 1 :])


def open_pride(page):
    page.click('.edit-pages a[href="#memories"]')
    page.locator("#id_pride").wait_for(state="visible")


def sample_cover(page):
    page.click('.edit-pages a[href="#recipe"]')
    page.set_input_files(
        "#id_image", {"name": "dish.jpg", "mimeType": "image/jpeg", "buffer": sample_image().read()}
    )
    expect(page.locator(".upload-preview")).to_be_visible()


def fill_signup_code(page):
    email = page.input_value("#id_username")
    page.click("#send-code")
    expect(page.locator("#send-code")).to_have_attribute("data-sent", "yes")
    page.fill("#id_code", signup_code_from_mail(email))


def household(browser, base, errors, login, lang, width):
    p = browser.new_page(locale=lang, viewport={"width": width, "height": 850})
    p.on("pageerror", lambda e: errors.append(str(e)))
    p.set_default_timeout(5000)
    p.goto(base + "/signup/")
    password = secrets.token_urlsafe(20)
    for name, value in dict(
        username=f"{login}@example.com",
        family="TEST " + login,
        password1=password,
        password2=password,
    ).items():
        p.fill("#id_" + name, value)
    p.select_option("#id_country", "CN")
    fill_signup_code(p)
    p.check("#id_authority")
    p.locator("form:has(#id_family) button:not([type=button])").click()
    expect(p).to_have_url(base + "/record/")
    return p


class TwoKitchens(StaticLiveServerTestCase):
    def test_journey(self):
        cache.clear()
        with sync_playwright() as tool:
            browser = tool.chromium.launch()
            try:
                pride = self.journey(browser)
            finally:
                browser.close()
        self.assertEqual(Note.objects.count(), 1)
        self.assertEqual(Book.objects.get().stars.count(), 1)
        self.assertEqual(Page.objects.get(number=2).doc["pride"], pride)
        self.assertEqual(
            Page.objects.get(number=2).doc["ingredients"][1],
            {"name": "第二种", "amount": "少许", "unit": ""},
        )

    def journey(self, browser):
        base = self.live_server_url
        errors = []

        a = household(browser, base, errors, "recorder", "zh-CN", 390)
        b = household(browser, base, errors, "guest", "en", 1200)
        a.goto(base + "/spring/")
        expect(a.locator(".question blockquote")).to_have_count(1)
        expect(a.locator(".question button")).to_have_count(0)
        a.click(".make-card")
        with a.expect_download() as download:
            a.click(".card-output a")
        with Image.open(download.value.path()) as poster:
            self.assertEqual(poster.format, "PNG")
            self.assertEqual(poster.width, 1080)
            poster.verify()
        a.goto(base + "/record/")
        # No real keys, model calls, personal data or recipe measurements.
        fake = {
            "format": "mama/1",
            "recipe": dict(
                title="TEST 菜",
                cook="TEST 家人",
                story="",
                language="zh",
                country="CN",
                region="浙江",
                no_region=False,
                city="",
                ingredients=[
                    dict(name="样本", amount="未知", unit=""),
                    dict(name="第二种", amount="少许"),
                ],
                steps=["待家人示范"],
                cues="未知",
                conditions="未知",
                yield_text="",
                substitutes="",
                storage="",
                unknown="待复核",
                pride="DO NOT AUTOFILL",
            ),
        }
        expect(a.locator("#key, #endpoint, #model, #organize")).to_have_count(0)
        a.on("dialog", lambda d: d.accept())
        a.click("#bring")
        a.fill("#raw", json.dumps(fake))
        a.click("button[name=import]")
        a.fill("#id_relation", "妈妈")
        open_pride(a)
        expect(a.locator("#id_pride")).to_have_value("")
        pride = "这句话是我自己写下来的。"
        expect(a.locator("#id_pride")).not_to_have_attribute("required", "")
        a.fill("#id_pride", pride)
        a.click('.edit-pages a[href="#recipe"]')
        expect(a.locator("[data-key=name]").nth(1)).to_have_value("第二种")
        a.set_input_files(
            "#id_image",
            {"name": "photo.jpg", "mimeType": "image/jpeg", "buffer": sample_image().read()},
        )
        a.click('.edit-pages a[href="#notes"]')
        a.click(PRIVATE_SAVE)
        expect(a.locator("#release")).to_be_visible()
        expect(a.locator(".postcard")).to_have_count(0)
        url = a.url
        self.assertEqual(b.request.get(url).status, 404)
        a.click("#release")
        expect(a.locator("[name=use_private_cover]")).to_have_count(0)
        a.click('.edit-pages a[href="#notes"]')
        add_test_english(a)
        a.click(PUBLISH_RECIPE)
        url = a.locator(".party-close").evaluate("a=>a.href")
        expect(a.locator(".party-quote")).to_have_text(pride)
        expect(a.locator(".party h1")).to_have_text("恭喜！你为妈妈创立了一个全球后援会！")
        lines = a.locator(".cheer-line")
        expect(lines).to_have_text(["你为妈妈创立了", "一个全球后援会！"])
        for width in (320, 390):
            a.set_viewport_size({"width": width, "height": 850})
            self.assertTrue(
                lines.evaluate_all(
                    """lines=>lines.every(el=>el.offsetHeight<=Math.ceil(parseFloat(getComputedStyle(el).lineHeight)))"""
                )
            )
        expect(a.locator(".party .publication-links a").first).to_have_attribute(
            "href", url.removeprefix(base) + "card/#share"
        )
        self.assertTrue(
            a.evaluate("""() => {
                const size = s => parseFloat(getComputedStyle(document.querySelector(s)).fontSize);
                return size(".party h1") > size(".party-quote");
            }""")
        )
        card = browser.new_page(
            storage_state=a.context.storage_state(),
            locale="zh-CN",
            viewport={"width": 390, "height": 850},
        )
        card.goto(a.locator("#party-options a").first.evaluate("link => link.href"))
        expect(card.locator("dialog#share-view[open]")).to_be_visible()
        with poster_image(card) as poster:
            self.assertEqual(poster.width, 1080)
            poster.verify()
        expect(card.locator("#download,#send-image,#copy-link,#wechat")).to_have_count(0)
        card.click("#share-close")
        expect(card.locator("#share-view")).to_be_hidden()
        expect(card.locator(".make-card")).to_be_enabled()
        card.close()
        a.click(".party-close")
        expect(a.locator("button[value=withdraw]")).to_be_visible()
        self.assertEqual(b.goto(url).status, 200)
        expect(b.locator(".full-photo")).to_be_visible()
        a.goto(url.split("/v/")[0] + "/memories/")
        expect(a.locator(".reel article img")).to_have_count(2)
        current_cover = a.locator(".reel article").filter(has_text="本版封面")
        current_cover.locator("button[value=hide]").click()
        self.assertEqual(b.request.get(url + "picture/").status, 404)
        current_cover.locator("button[value=publish]").click()
        expect(a.locator(".reel article button[value=hide]")).to_be_visible()
        a.locator(".write-memory > summary").click()
        a.fill('textarea[name="text"]', "PRIVATE TABLE TALK")
        batch = [
            {"name": name, "mimeType": "image/jpeg", "buffer": sample_image().read()}
            for name in ["a.jpg", "b.jpg"]
        ]
        a.set_input_files('input[name="photos"]', batch)
        expect(a.locator(".picks img")).to_have_count(2)
        a.click(".clear-selection")
        expect(a.locator(".picks img")).to_have_count(0)
        expect(a.locator("textarea[name=text]")).to_have_value("PRIVATE TABLE TALK")
        a.set_input_files('input[name="photos"]', batch)
        expect(a.locator("input[name=permission]")).to_have_count(0)
        a.uncheck("form:has([name=photos]) [name=publish_memories]")
        a.locator('form:has(input[name="photos"]) > button').click()
        expect(a.locator(".reel article")).to_have_count(5)
        # The public copy and its private original must both survive parallel
        # fetches. Check again after navigating away with the same session.
        images = a.locator(".reel article img")
        expect(images).to_have_count(4)
        images.evaluate_all("images => Promise.all(images.map(i=>i.decode()))")
        a.goto(url)
        expect(a.locator("button[value=withdraw]")).to_be_visible()
        b.reload()
        expect(b.locator(".full-photo img")).to_be_visible()
        expect(b.locator("body")).not_to_contain_text("PRIVATE TABLE TALK")
        b.click("button[value=star]")
        expect(b.locator("button[value=unstar]")).to_be_visible()
        b.locator("details:has(#id_result)").evaluate("(el)=>el.open=true")
        b.select_option("#id_kind", "success")
        b.fill("#id_result", "TEST result")
        b.click("#write .optional-place summary")
        b.select_option("#id_country", "FR")
        expect(b.locator("#id_share_origin")).to_have_count(0)
        b.click("button[value=note]")
        expect(b.locator("body")).to_contain_text("TEST result")
        self.assertEqual(b.request.get(url + "export/").json()["recipe"]["pride"], pride)
        expect(b.locator(".card-quote")).to_have_text(pride)
        expect(b.locator(".card-stats")).to_contain_text("1 Star")
        b.click(".make-card")
        expect(b.locator("#poster")).to_be_visible(timeout=10000)
        b.click("#share-close")
        album_path = a.locator('a[href^="/family/"]').first.get_attribute("href")
        guest = browser.new_page(
            is_mobile=True,
            has_touch=True,
            java_script_enabled=False,
            viewport={"width": 375, "height": 812},
        )
        guest.goto(url + "card/")
        guest.locator(".scan-open").click()
        expect(guest).to_have_url(url)
        note_path = b.locator(".honor a[href^='/recreation/']").get_attribute("href")
        for path in [album_path, album_path + "honors/", note_path]:
            self.assertEqual(guest.goto(base + path + "?utm_source=test").status, 200)
            expect(guest.locator('meta[property="og:url"]')).to_have_attribute(
                "content", base + path
            )
        expect(guest.locator("body")).to_contain_text("TEST result")
        guest.close()
        for page in [a, b]:
            for path in ["/", album_path, "/record/", url, "/about/"]:
                page.goto(base + path if path.startswith("/") else path)
                if path in (album_path, url):
                    expect(page.locator(".honor a[href^='/recreation/']")).to_be_visible()
                    expect(page.locator(".card-stats")).to_contain_text(
                        "1 颗星" if page == a else "1 Star"
                    )
                if path in ("/", album_path, url):
                    # Only the active reading is visible when both languages are in the DOM.
                    expect(page.locator("blockquote.pride")).to_have_text(pride, use_inner_text=True)
                self.assertTrue(
                    page.evaluate("document.documentElement.scrollWidth<=innerWidth"),
                    (page.url, page.viewport_size),
                )
        # Private mail is consent-based and never appears in the public notes.
        b.goto(url)
        b.click(".invitation summary")
        expect(b.locator(".invitation textarea")).to_have_count(0)
        b.check('.invitation input[value="memory"]')
        b.click(".invitation button")
        expect(b.locator("button[value=cancel]")).to_be_visible()
        expect(b.locator("textarea[name=body]")).to_have_count(0)
        a.goto(base + "/inbox/")
        expect(a.locator(".envelope")).to_contain_text("有人想和我家通信")
        a.click(".envelope")
        expect(a.locator("button[value=accept]")).to_be_visible()
        a.click("button[value=accept]")
        expect(a.locator("button[value=write]")).to_be_visible()
        b.reload()
        b.fill("textarea[name=body]", "TEST family correspondence")
        b.click("button[value=write]")
        expect(b.locator(".private-body")).to_have_text("TEST family correspondence")
        a.reload()
        expect(a.locator(".private-body")).to_have_text("TEST family correspondence")
        a.click(".compose summary")
        a.fill("textarea[name=body]", "测试回信")
        a.click("button[value=write]")
        expect(a.locator(".private-body")).to_have_count(2)
        b.reload()
        expect(b.locator(".private-body").first).to_have_text("测试回信")
        self.assertNotIn("TEST family correspondence", b.request.get(url + "export/").text())
        for tab in (a, b):
            self.assertTrue(tab.evaluate("document.documentElement.scrollWidth<=innerWidth"))
        a.locator("details:has(button[value=close]) summary").click()
        a.click("button[value=close]")
        expect(a.locator("textarea[name=body]")).to_have_count(0)
        b.reload()
        expect(b.locator("textarea[name=body]")).to_have_count(0)
        a.goto(url + "languages/")
        rows = json.loads(a.locator("#lines").text_content())
        expect(a.locator("#key, #endpoint, #model, #organize")).to_have_count(0)
        a.click("[data-copy-language=en]")
        self.assertIn("(en)", a.input_value("#notes"))
        self.assertIn("浙江", a.input_value("#notes"))
        self.assertIn("CN", a.input_value("#notes"))
        a.click("[data-copy-language=it]")
        self.assertIn("(it)", a.input_value("#notes"))
        self.assertTrue(a.input_value("#notes").endswith("\n" + numbered_translation("it", rows)))
        reply = numbered_translation("it", ["IT " + s for s in rows])
        a.set_input_files(
            "[data-file-language=it]", {"name": "reply.txt", "mimeType": "text/plain", "buffer": reply.encode()}
        )
        expect(a.locator("#review")).to_contain_text("IT " + pride)
        a.locator("form:has(#raw) button").click()
        expect(a).to_have_url(url)
        visitor = browser.new_page(locale="it-IT", viewport={"width": 390, "height": 820})
        visitor.add_init_script("Object.defineProperty(window,'Translator',{value:undefined});")
        visitor.goto(base + "/")
        expect(visitor.locator(".pride .reading")).to_have_text("IT " + pride)
        manual = browser.new_page(locale="it-IT", java_script_enabled=False)
        manual.goto(url)
        expect(manual.locator(".pride .reading")).to_have_text("IT " + pride)
        expect(manual.locator(".pride .reading")).to_be_visible()
        manual.click("#family-reading-link a")
        expect(manual.locator(".pride .reading")).to_be_hidden()
        expect(manual.locator(".pride .source")).to_be_visible()
        manual.click("#family-reading-link a")
        expect(manual.locator(".pride .reading")).to_be_visible()
        manual.close()
        visitor.goto(url)
        expect(visitor.locator("#family-reading-link")).to_be_hidden()
        expect(visitor.locator(".pride .reading")).to_be_visible()
        visitor.click("#original")
        expect(visitor.locator(".pride .reading")).to_be_hidden()
        expect(visitor.locator(".pride .source")).to_have_text(pride)
        visitor.click("#original")
        expect(visitor.locator(".pride .reading")).to_be_visible()
        visitor.select_option("select.locale", "zh-hans")
        expect(visitor.locator("html")).to_have_attribute("lang", "zh-hans")
        expect(visitor.locator(".pride")).to_have_text(pride)
        a.goto(url)
        expect(a.locator("button[value=withdraw]")).to_contain_text("家庭记忆转为私藏")
        a.click("button[value=withdraw]")
        expect(a.locator("#release")).to_be_visible()
        self.assertEqual(b.request.get(url + "picture/").status, 404)
        self.assertFalse(errors, errors)
        return pride


class ChatImport(StaticLiveServerTestCase):
    @override_settings(LEGACY_GUEST_PREVIEW=True)
    def test_corrected_reply_pastes_without_the_failed_draft(self):
        from pathlib import Path

        fixtures = Path(__file__).parent / "fixtures"
        failed = '{"recipe":{"title":"PRIVATE_UNFINISHED</textarea><b>old</b>"'
        with sync_playwright() as pw:
            for engine in (pw.chromium, pw.webkit):
                with self.subTest(engine=engine.name), engine.launch() as browser:
                    p = browser.new_page(
                        locale="zh-CN", is_mobile=True, has_touch=True,
                        viewport={"width": 320, "height": 740},
                    )
                    p.set_default_timeout(3500)
                    p.goto(self.live_server_url + "/start/")
                    p.click("#bring")
                    p.fill("#raw", failed)
                    p.tap("button[name=import]")
                    expect(p.locator("#raw")).to_be_in_viewport()
                    # A phone paste inserts at the caret. fill() would hide stale text.
                    text = (fixtures / "gemini-draft.txt").read_text()
                    p.tap("#raw")
                    p.keyboard.insert_text(text)
                    self.assertEqual(p.input_value("#raw"), text)
                    self.assertNotIn("PRIVATE_UNFINISHED", p.input_value("#repair-text"))
                    old = p.locator(".repair textarea:not(#repair-text)")
                    expect(old).to_be_hidden()
                    old.locator("..").locator("summary").click()
                    expect(old).to_have_value(failed)
                    self.assertTrue(old.evaluate("el => el.readOnly && !el.name"))
                    with p.expect_request(lambda req: req.method == "POST") as sent:
                        p.tap("button[name=import]")
                    self.assertNotIn(b"PRIVATE_UNFINISHED", sent.value.post_data_buffer)
                    expect(p.locator("h1")).to_have_text("厨房记忆")

    @override_settings(LEGACY_GUEST_PREVIEW=True)
    def test_preview_input_stays_local_until_ready(self):
        from pathlib import Path
        from unittest.mock import patch

        from . import intake

        cache.clear()
        text = (Path(__file__).parent / "fixtures/gemini-draft.txt").read_text()
        file = dict(
            name="reply.txt",
            mimeType="text/plain",
            buffer=text.replace("厨房记忆", "文件样本").encode(),
        )
        with sync_playwright() as pw:
            for engine in (pw.chromium, pw.webkit):
                browser = engine.launch()
                p = browser.new_page(
                    is_mobile=True, locale="zh-CN", viewport={"width": 320, "height": 740}
                )
                p.set_default_timeout(4000)
                sent = []
                p.on("request", lambda req: sent.append(req.url) if req.method == "POST" else None)
                for source, title in (("text", "厨房记忆"), ("file", "文件样本")):
                    p.goto(self.live_server_url + "/start/")
                    p.click("#bring")
                    sent.clear()
                    if source == "text":
                        p.fill("#raw", "家" * 166667)
                        p.click("[name=import]")
                        expect(p.locator("#import-note")).to_contain_text("500 KB")
                    p.fill("#raw", text)
                    p.context.set_offline(True)
                    p.click("[name=import]")
                    expect(p.locator("#import-note")).to_contain_text("联网", timeout=1200)
                    expect(p.locator("#raw")).to_have_value(text)
                    p.context.set_offline(False)
                    p.set_input_files("[name=document]", dict(file, buffer=b"x" * 500001))
                    p.click("[name=import]")
                    expect(p.locator("#import-note")).to_contain_text("二选一")
                    p.select_option("#import-source", "file")
                    p.click("[name=import]")
                    expect(p.locator("#import-note")).to_contain_text("500 KB")
                    p.set_input_files("[name=document]", file)
                    expect(p.locator("#import-source")).to_have_value("")
                    p.select_option("#import-source", source)
                    self.assertTrue(p.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                    self.assertEqual(sent, [])
                    with patch.object(intake, "read_input", wraps=intake.read_input) as received:
                        p.click("[name=import]")
                        expect(p.locator("h1")).to_have_text(title)
                    self.assertEqual(sent, [self.live_server_url + "/start/"])
                    received.assert_called_once()
                    req = received.call_args.args[0]
                    self.assertEqual("document" in req.FILES, source == "file")
                    self.assertEqual("raw" in req.POST, source == "text")
                browser.close()

    def test_measurement_cell(self):
        cache.clear()
        with sync_playwright() as tool:
            browser = tool.chromium.launch()
            errors = []
            a = household(browser, self.live_server_url, errors, "author", "zh-CN", 375)
            rows = [
                dict(
                    name="盐",
                    amount="10",
                    unit="g",
                    original="约等于我妈妈捏的一撮",
                    basis="measured",
                ),
                dict(name="米饭", amount="", unit="", original="用奶奶的饭碗盛满一碗"),
                dict(name="肉", amount="", unit="", original="爸爸的手掌那么大一块肉"),
                dict(name="油", amount="", unit="", original="刚好盖住锅底"),
                dict(name="水", amount="", unit="", original="没过第一节指关节"),
                dict(name="测试项", amount="10", unit="g", original="示例原话", basis="estimated"),
            ]
            a.click("#bring")
            a.fill(
                "#raw",
                json.dumps(
                    dict(
                        recipe=dict(
                            title="TEST",
                            cook="TEST",
                            country="CN",
                            region="浙江",
                            language="zh",
                            ingredients=rows,
                            steps=["测试步骤"],
                            relation="妈妈",
                        )
                    )
                ),
            )
            a.click("button[name=import]")
            open_pride(a)
            expect(a.locator("#id_pride")).to_have_value("")
            a.fill("#id_pride", "测试用手写宣言")
            sample_cover(a)
            a.click('.edit-pages a[href="#notes"]')
            add_test_english(a)
            a.click(PUBLISH_RECIPE)
            a.click(".party-close")
            expect(a.locator("[value=withdraw]")).to_be_visible()
            cells = a.locator(".ingredient strong")
            expect(cells.first.locator("small")).to_have_text(rows[0]["original"])
            self.assertGreaterEqual(
                cells.first.locator("small").evaluate("el=>parseFloat(getComputedStyle(el).fontSize)"),
                15,
            )
            expect(cells.nth(1)).to_have_text(rows[1]["original"])
            expect(cells.nth(1).locator("small")).to_have_count(0)
            expect(cells.last).to_contain_text("约 10 g")
            expect(cells.last).to_contain_text("AI 估算")
            a.evaluate("document.fonts.ready")
            for width in (320, 375, 430):
                a.set_viewport_size({"width": width, "height": 840})
                self.assertEqual(
                    cells.nth(1).locator("span").evaluate("el=>el.getClientRects().length"), 1
                )
                self.assertTrue(
                    cells.evaluate_all(
                        "cells=>cells.every(el=>el.scrollWidth<=el.clientWidth+1 && el.getBoundingClientRect().right<=innerWidth)"
                    )
                )
            a.locator('a[href$="/edit/?revise=1"]').click()
            a.click('.edit-pages a[href="#recipe"]')
            expect(a.locator("[data-doc=title]")).to_have_value("TEST")
            open_pride(a)
            expect(a.locator("#id_pride")).to_have_value("测试用手写宣言")
            # The previous non-script editor remains available too.
            a.goto(a.url.split("?")[0] + "?manual=1")
            expect(a.locator(".ingredients select").last).to_have_value("estimated")
            from .measures import parse_row

            self.assertEqual(
                [
                    parse_row(line)
                    for line in a.locator("#id_ingredients").input_value().splitlines()
                ],
                rows,
            )
            a.click("form:has(#id_ingredients) button[name=publish_recipe][value=private]")
            expect(a.locator("#release")).to_be_visible()
            self.assertEqual(a.request.get(a.url + "export/").json()["recipe"]["ingredients"], rows)
            self.assertEqual(errors, [])
            browser.close()

    def test_everyday_recipes(self):
        """Replay confirmed interview exports locally, without a model or live posts."""
        from jsonschema import validate

        from . import intake, protocol
        from .models import Memory

        cache.clear()
        cases = [
            dict(
                title="博士面",
                ingredients=[
                    dict(name=name, amount="", unit="") for name in ("康师傅红烧牛肉方便面", "开水")
                ],
                conditions="一本专业书",
                steps=["按照包装说明冲泡", "用专业书压住泡面盖"],
                memories=[
                    dict(kind="story", text="TEST 私人回忆"),
                    dict(kind="story", text="家庭玩笑：TEST 私人原话"),
                ],
            ),
            dict(
                title="剩菜递归",
                ingredients=[
                    dict(name=name, amount="不固定", unit="")
                    for name in ("上一轮剩菜", "剩饭", "外出用餐打包的食物", "当日新增食材")
                ],
                steps=["将手头的食材重新炒制"],
                festivals=["Recursive Leftovers"],
            ),
        ]
        with sync_playwright() as tool:
            browser = tool.chromium.launch()
            errors = []
            a = household(browser, self.live_server_url, errors, "owner", "zh-CN", 390)
            b = household(browser, self.live_server_url, errors, "reader", "zh-CN", 375)
            a.context.grant_permissions(["clipboard-read", "clipboard-write"])
            a.goto(self.live_server_url + "/start/?interview=1")
            a.click("#interview-copy")
            self.assertIn("不强求量化", a.evaluate("navigator.clipboard.readText()"))
            a.click("#export-copy")
            prompt = a.evaluate("navigator.clipboard.readText()")
            self.assertIn("日常物件、称量工具", prompt)
            self.assertIn("不再询问是否收录", prompt)
            self.assertIn("未称重不等于用量未知", prompt)
            schema = json.loads(prompt.strip().splitlines()[-1])
            for index, case in enumerate(cases):
                packet = dict(
                    format="mama/1",
                    recipe=dict(cook="TEST", language="zh", country="CN", region="浙江", **case),
                )
                validate(packet, schema)
                raw = json.dumps(packet, ensure_ascii=False)
                a.goto(self.live_server_url + "/record/")
                a.click("#bring")
                if index:
                    a.set_input_files(
                        "input[name=document]",
                        dict(name="test.json", mimeType="application/json", buffer=raw.encode()),
                    )
                else:
                    a.fill("#raw", raw)
                a.click("button[name=import]")
                a.fill("#id_relation", "妈妈")
                a.click('.edit-pages a[href="#recipe"]')
                self.assertEqual(a.locator("[data-key=step]").evaluate_all("els=>els.map(el=>el.value)"), case["steps"])
                open_pride(a)
                expect(a.locator("#id_pride")).to_have_value("")
                a.fill("#id_pride", "测试用手写宣言")
                a.click('.edit-pages a[href="#notes"]')
                a.click(PRIVATE_SAVE)
                expect(a.locator("#release")).to_be_visible()
                url = a.url
                self.assertEqual(b.request.get(url).status, 404)
                a.click("#release")
                sample_cover(a)
                a.click('.edit-pages a[href="#notes"]')
                add_test_english(a)
                a.click(PUBLISH_RECIPE)
                if not index:
                    a.click(".party-close")
                expect(a.locator("[value=withdraw]")).to_be_visible()
                url = a.url
                self.assertEqual(b.goto(url).status, 200)
                expect(b.locator("#steps li")).to_have_text(case["steps"])
                expect(b.locator(".ingredient strong")).to_have_text(
                    [i["amount"] or "未确认" for i in case["ingredients"]]
                )
                if not index:
                    expect(b.locator("#recipe")).to_contain_text("一本专业书")
                for memory in cases[0]["memories"]:
                    self.assertNotIn(memory["text"], b.content())
                b.click("button[value=star]")
                expect(b.locator("button[value=unstar]")).to_be_visible()
                b.locator("details:has(#id_result)").evaluate("(el)=>el.open=true")
                b.select_option("#id_kind", "success")
                b.fill("#id_result", "TEST result")
                b.click("button[value=note]")
                expect(b.locator("body")).to_contain_text("TEST result")
                result = b.request.get(url + "export/").text()
                recipe = protocol.parse(result)["recipe"]
                self.assertEqual(recipe["ingredients"], case["ingredients"])
                self.assertEqual(recipe["steps"], case["steps"])
                self.assertEqual(recipe["conditions"], case.get("conditions", ""))
                self.assertFalse(recipe["storage"])
                self.assertFalse(recipe["cues"])
                self.assertEqual(intake.unpack(result)["steps"], case["steps"])
                for memory in cases[0]["memories"]:
                    self.assertNotIn(memory["text"], result)
            b.click(".tag-links a[href*='festival=']")
            expect(b.locator("body")).to_contain_text(cases[1]["title"])
            self.assertEqual(errors, [])
            browser.close()
        self.assertEqual(Memory.objects.filter(public=False).count(), 2)
        self.assertEqual(Note.objects.count(), 2)
        self.assertEqual(Book.objects.filter(public=True).count(), 2)

    def test_compare_missing_family_measure(self):
        from pathlib import Path

        fixtures = Path(__file__).parent / "fixtures"
        first = (fixtures / "chatgpt-measures.txt").read_text()
        updated = (fixtures / "chatgpt-measures-update.txt").read_text()
        partial = json.loads(updated)
        partial["recipe"]["ingredients"][1].pop("original")
        cache.clear()
        errors = []
        with sync_playwright() as pw:
            for engine, lang in [(pw.chromium, "zh-CN"), (pw.webkit, "ja")]:
                with self.subTest(lang=lang), engine.launch() as browser:
                    p = household(
                        browser, self.live_server_url, errors, "measure-" + lang, lang, 320
                    )
                    p.click("#bring")
                    p.fill("#raw", first)
                    p.click("button[name=import]")
                    open_pride(p)
                    p.fill("#id_pride", "SECRET PRIDE")
                    p.click('.edit-pages a[href="#notes"]')
                    p.click(PRIVATE_SAVE)
                    p.click('a[href$="/edit/?interview=1"]')
                    path = p.url
                    p.click("#bring")
                    p.fill("#raw", json.dumps(partial, ensure_ascii=False))
                    p.click("button[name=import]")
                    expect(p.locator(".revision")).to_contain_text("抓一小把")
                    expect(p.locator("#repair-text")).to_have_count(0)
                    self.assertTrue(p.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                    p.go_back()
                    expect(p).to_have_url(path.split("?")[0] + "?import=1")
                    changed = json.loads(updated)
                    changed["recipe"]["ingredients"][1]["unit"] = "kg"
                    p.fill("#raw", json.dumps(changed, ensure_ascii=False))
                    p.click("button[name=import]")
                    comparison = p.locator(".revision")
                    expect(comparison).to_contain_text("18 g")
                    expect(comparison).to_contain_text("18 kg")
                    expect(p.locator("#repair-text")).to_have_count(0)
                    p.go_back()
                    p.fill("#raw", updated)
                    p.click("button[name=import]")
                    expect(p.locator(".repair")).to_have_count(0)
                    open_pride(p)
                    expect(p.locator("#id_pride")).to_have_value("")
                    p.click('.edit-pages a[href="#notes"]')
                    p.click(PRIVATE_SAVE)
                    expect(p.locator("#recipe")).to_contain_text("抓一小把")
        self.assertEqual(errors, [])
        self.assertEqual(Page.objects.count(), 4)
        self.assertFalse(Book.objects.filter(public=True).exists())
        for version in Page.objects.filter(number=2):
            self.assertEqual(
                version.doc["ingredients"], json.loads(updated)["recipe"]["ingredients"]
            )

    def test_chat_and_file(self):
        from pathlib import Path

        fixtures = Path(__file__).parent / "fixtures"
        cache.clear()
        with sync_playwright() as tool:
            browser = tool.chromium.launch()
            p = browser.new_context(
                locale="zh-CN",
                permissions=["clipboard-read", "clipboard-write"],
                viewport={"width": 390, "height": 844},
            ).new_page()
            p.set_default_timeout(4000)
            p.goto(self.live_server_url + "/start/")
            p.click('a[href^="/signup/"]')
            password = secrets.token_urlsafe(24)
            for field, value in {
                "username": "chat-recorder@example.com",
                "family": "TEST",
                "password1": password,
                "password2": password,
            }.items():
                p.fill("#id_" + field, value)
            p.select_option("#id_country", "CN")
            fill_signup_code(p)
            p.check("#id_authority")
            p.locator("form:has(#id_family) button:not([type=button])").click()
            p.click("#interview-copy")
            interview = p.evaluate("navigator.clipboard.readText()")
            link = self.live_server_url + "/start/#export-copy"
            expected = (fixtures.parent.parent / "static/interview-zh.txt").read_text(
                encoding="utf-8-sig"
            )
            self.assertEqual(interview, expected)
            p.goto(self.live_server_url + "/")
            p.goto(link)
            expect(p.locator("#export-copy")).to_be_in_viewport()
            p.click("#export-copy")
            self.assertEqual(
                p.evaluate("navigator.clipboard.readText()"),
                (fixtures.parent.parent / "static/export-zh.txt").read_text(encoding="utf-8-sig"),
            )
            expect(p.locator("#export-copy")).to_contain_text("原对话")
            p.click("#bring")
            p.fill("#raw", '{"recipe":{"title":"PRIVATE UNFINISHED"')
            p.click("button[name=import]")
            p.click('[data-copy-prompt="repair-text"]')
            correction = p.evaluate("navigator.clipboard.readText()")
            self.assertNotIn("PRIVATE UNFINISHED", correction)
            self.assertIn("mama/1", correction)
            p.fill("#raw", (fixtures / "gemini-draft.txt").read_text())
            p.click("button[name=import]")
            expect(p.locator("h1")).to_have_text("厨房记忆")
            expect(p.locator("#recipe")).to_contain_text("没标签的瓶子里是什么")
            expect(p.locator("#id_pride")).to_have_value("")
            open_pride(p)
            p.fill("#id_pride", "测试用手写宣言")
            p.click('.edit-pages a[href="#notes"]')
            p.click(PRIVATE_SAVE)
            expect(p.locator("button[value=publish]")).to_have_count(0)
            p.click('a[href$="/edit/?interview=1"]')
            p.click(".follow-up summary:first-of-type >> nth=0")
            p.click('[data-copy-prompt="follow-text"]')
            follow = p.evaluate("navigator.clipboard.readText()")
            self.assertIn("没标签的瓶子里是什么", follow)
            self.assertNotIn("测试用手写宣言", follow)
            p.click("#bring")
            p.set_input_files("input[name=document]", fixtures / "qwen-draft.txt")
            p.click("button[name=import]")
            expect(p.locator(".revision details[open]")).to_have_count(0)
            omissions = p.locator(".revision details").filter(has_text="新版没写")
            expect(omissions).to_have_count(2)
            expect(omissions.filter(has_text="原话语言")).to_be_visible()
            expect(omissions.filter(has_text="下次想问")).to_contain_text("没标签的瓶子里是什么")
            expect(p.locator("#id_pride")).to_have_value("")
            p.click('.edit-pages a[href="#notes"]')
            p.click(PRIVATE_SAVE)
            p.click('a[href$="/memories/"]')
            expect(p.locator(".memory")).to_contain_text("来一点儿")
            browser.close()
        self.assertEqual(Page.objects.count(), 2)
        self.assertFalse(Book.objects.get().public)
        for page in Page.objects.all():
            self.assertEqual(page.doc["ingredients"], [])
            self.assertEqual(page.doc["country"], "")


class MobileShare(StaticLiveServerTestCase):
    def test_mobile_read_and_import(self):
        from pathlib import Path

        from django.contrib.auth.models import User

        from .models import Family

        cache.clear()
        user = User.objects.create_user("mobile")
        family = Family.objects.create(name="TEST kitchen", manager=user)
        self.client.force_login(user)
        draft = (Path(__file__).parent / "fixtures/gemini-draft.txt").read_text()
        with sync_playwright() as tool:
            for engine, agent, width in [
                (tool.chromium, "MicroMessenger", 390),
                (tool.webkit, "Weibo", 375),
                (tool.chromium, "Reddit", 360),
            ]:
                browser = engine.launch()
                try:
                    context = browser.new_context(
                        is_mobile=True,
                        has_touch=True,
                        locale="zh-CN",
                        user_agent="Mozilla/5.0 " + agent,
                        viewport={"width": width, "height": 820},
                    )
                    context.add_cookies(
                        [
                            {
                                "name": "sessionid",
                                "value": self.client.cookies["sessionid"].value,
                                "url": self.live_server_url,
                            }
                        ]
                    )
                    p = context.new_page()
                    p.set_default_timeout(5000)
                    p.goto(self.live_server_url + "/record/")
                    p.click("#bring")
                    p.tap("#raw")
                    if engine.name == "chromium":
                        context.grant_permissions(["clipboard-read", "clipboard-write"])
                        p.evaluate("(text) => navigator.clipboard.writeText(text)", draft)
                        p.keyboard.press("ControlOrMeta+v")
                    else:
                        p.keyboard.insert_text(draft)
                    expect(p.locator("#raw")).to_have_value(draft, timeout=2000)
                    p.tap("button[name=import]")
                    expect(p.locator("#recipe")).to_contain_text("没标签的瓶子里是什么")
                    open_pride(p)
                    p.fill("#id_pride", "测试家庭的手写宣言")
                    p.set_input_files(
                        "#id_image",
                        {
                            "name": "mobile.jpg",
                            "mimeType": "image/jpeg",
                            "buffer": sample_image().read(),
                        },
                    )
                    expect(p.locator(".upload-preview")).to_be_visible()
                    p.click('.edit-pages a[href="#notes"]')
                    p.tap(PRIVATE_SAVE)
                    expect(p.locator(".full-photo img")).to_be_visible()
                    expect(p.locator(".postcard")).to_have_count(0)
                finally:
                    browser.close()
        self.assertEqual(family.books.count(), 3)
        for book in family.books.all():
            self.assertTrue(book.latest.photo)
            self.assertFalse(book.public)


def check_recovered_covers():
    """Run in a child process using only the recovered database and local files."""
    from django.conf import settings
    from django.contrib.sessions.models import Session
    from django.contrib.staticfiles.handlers import StaticFilesHandler
    from django.core.management import call_command
    from django.test import Client
    from django.test.testcases import LiveServerThread

    assert not settings.PHOTO_BUCKET and not Session.objects.exists()
    call_command("prepare_covers")
    guest = Client(HTTP_HOST="localhost")
    owner = Client(HTTP_HOST="localhost")
    shared, hidden = Page.objects.filter(approved=True).order_by("pk")
    owner.force_login(shared.book.family.manager)
    for p in (shared, hidden):
        url = p.get_absolute_url()
        assert guest.get(url).status_code == 200
        for part in ("", "?thumb=1", "?mask=1"):
            path = url + "picture/" + part
            assert guest.get(path).status_code == (200 if p == shared else 404)
            assert owner.get(path).status_code == 200
        assert guest.get(url + "original/").status_code == 404
        assert owner.get(url + "original/").status_code == 200

    server = LiveServerThread("127.0.0.1", StaticFilesHandler)
    server.start()
    try:
        assert server.is_ready.wait(10)
        if server.error:
            raise server.error
        base = f"http://127.0.0.1:{server.port}"
        external = []

        def local_only(route):
            if route.request.url.startswith(base + "/"):
                return route.continue_()
            external.append(route.request.resource_type)
            route.abort()

        with sync_playwright() as pw:
            for engine in (pw.chromium, pw.webkit):
                with engine.launch() as browser:
                    page = browser.new_page(
                        is_mobile=True,
                        has_touch=True,
                        locale="zh-CN",
                        viewport=dict(width=360, height=800),
                    )
                    page.route("**/*", local_only)
                    assert page.goto(base + shared.get_absolute_url()).status == 200
                    expect(page.locator(".full-photo.layered")).to_be_visible()
                    page.tap("#save", timeout=5000)
                    poster = page.locator("#poster")
                    expect(poster).to_be_visible(timeout=8000)
                    assert poster.evaluate("e=>e.naturalWidth") == 1080
                    assert page.goto(base + hidden.get_absolute_url()).status == 200
                    expect(page.locator(".full-photo")).to_have_count(0)
                    assert not external, external
    finally:
        server.terminate()


class MobilePrivateAlbum(StaticLiveServerTestCase):
    def test_only_selected_memories_enter_private_album(self):
        from unittest.mock import patch

        from django.contrib.auth.models import User

        from . import intake
        from .models import Family

        cache.clear()
        home = Family.objects.create(manager=User.objects.create_user("owner"), name="TEST")
        book = Book.objects.create(family=home, public=True)
        doc = dict(
            title="TEST", pride="ORIGINAL", language="zh", cook="家人", ingredients=[], steps=[]
        )
        page = book.pages.create(number=1, approved=True, doc=doc)
        self.client.force_login(home.manager)
        url = self.live_server_url + book.get_absolute_url() + "memories/"
        draft = json.dumps(
            {"recipe": {"memories": [{"kind": "interview", "text": "PRIVATE_SELECTED"}]}}
        )
        with sync_playwright() as pw:
            for engine in (pw.chromium, pw.webkit):
                with engine.launch() as browser:
                    p = browser.new_page(
                        locale="zh-CN", is_mobile=True, viewport={"width": 320, "height": 740}
                    )
                    p.set_default_timeout(3500)
                    p.context.add_cookies(
                        [
                            dict(
                                name="sessionid",
                                value=self.client.cookies["sessionid"].value,
                                url=self.live_server_url,
                            )
                        ]
                    )
                    p.goto(url)
                    p.locator("details:has(#raw)>summary").click()
                    p.fill("#raw", '{"recipe":{"memories":["PRIVATE_INVALID"')
                    p.click("button[name=import]")
                    expect(p.locator("#repair-text")).to_have_count(1)
                    expect(p.locator("#raw")).to_have_value("")
                    p.fill("#raw", draft)
                    p.set_input_files(
                        "[name=document]",
                        dict(
                            name="story.txt",
                            mimeType="text/plain",
                            buffer=draft.replace("SELECTED", "OTHER").encode(),
                        ),
                    )
                    p.click("button[name=import]")
                    expect(p.locator("#import-note")).to_contain_text("二选一", timeout=1200)
                    p.uncheck("form:has(#raw) [name=publish_memories]")
                    p.select_option("#import-source", "text")
                    with patch.object(intake, "read_input", wraps=intake.read_input) as received:
                        p.click("button[name=import]")
                        expect(p.locator("#raw")).to_have_value("")
                    received.assert_called_once()
                    self.assertNotIn("document", received.call_args.args[0].FILES)
        page.refresh_from_db()
        self.assertEqual(page.doc, doc)
        self.assertEqual(book.memories.get().text, "PRIVATE_SELECTED")
        self.assertFalse(book.memories.get().public)

    def test_shared_memory_returns_to_public_recipe(self):
        from io import BytesIO

        from django.contrib.auth.models import User

        from .models import Family

        cache.clear()
        family = Family.objects.create(manager=User.objects.create_user("album-share"), name="TEST")
        book = Book.objects.create(family=family, public=True)
        recipe = book.pages.create(
            number=1,
            approved=True,
            doc=dict(
                title="测试菜名",
                language="zh",
                pride="测试原话！",
                country="CN",
                cook="测试署名",
                ingredients=[],
                steps=[],
            ),
        )
        item = book.memories.create(kind="story", text="STORY_BODY", public=True)
        book.memories.create(kind="story", text="PRIVATE_BODY")
        url = self.live_server_url + item.get_absolute_url()
        with sync_playwright() as pw:
            for engine, locale in [(pw.webkit, "zh-CN"), (pw.chromium, "es")]:
                with self.subTest(engine=engine.name), engine.launch() as browser:
                    p = browser.new_page(
                        is_mobile=True,
                        has_touch=True,
                        locale=locale,
                        viewport={"width": 320, "height": 760},
                    )
                    p.set_default_timeout(5000)
                    p.add_init_script("""Object.defineProperties(navigator,{
                        share:{value:undefined},clipboard:{value:undefined}
                    });""")
                    p.goto(url + "?from=test")
                    p.tap(".postcard .share")
                    expect(p.locator(".card-status input")).to_have_value(url)
                    self.assertTrue(p.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                    visitor = browser.new_page(
                        java_script_enabled=False,
                        locale=locale,
                        viewport={"width": 320, "height": 760},
                    )
                    visitor.goto(p.input_value(".card-status input"))
                    expect(visitor.locator("main")).to_contain_text("STORY_BODY")
                    image = visitor.locator('meta[property="og:image"]').get_attribute("content")
                    response = visitor.request.get(image)
                    self.assertTrue(response.ok)
                    self.assertEqual(Image.open(BytesIO(response.body())).size, (1200, 630))
                    visitor.click('main a[href="' + recipe.get_absolute_url() + '"]')
                    expect(visitor.locator("#dish")).to_contain_text("测试菜名")
                    expect(visitor.locator("main")).not_to_contain_text("PRIVATE_BODY")
                    visitor.click(".shared-reel a")
                    expect(visitor).to_have_url(url)

    def test_remove_only_after_private_preview(self):
        from django.contrib.auth.models import User

        from . import media
        from .locales import LANGUAGES, READING
        from .models import Family

        cache.clear()
        user = User.objects.create_user("album-test")
        family = Family.objects.create(manager=user, name="TEST")
        self.client.force_login(user)
        cases = []
        for lang, _ in LANGUAGES:
            book = Book.objects.create(family=family, public=True)
            photo = media.fallback(family, sample_image().read(), None)
            book.pages.create(number=1, portrait=photo, doc={"title": "TEST"}, approved=True)
            story = book.memories.create(kind="story", text="TEST PRIVATE")
            item = book.memories.create(kind="photo", portrait=photo, public=True)
            cases.append((lang, book, story, item))
        with sync_playwright() as pw, pw.webkit.launch() as webkit, pw.chromium.launch() as chrome:
            for i, (lang, book, story, item) in enumerate(cases):
                with self.subTest(lang=lang):
                    browser = webkit if i % 2 == 0 else chrome
                    p = browser.new_page(
                        is_mobile=True,
                        has_touch=True,
                        locale=lang,
                        viewport={"width": 320, "height": 810},
                    )
                    p.set_default_timeout(4000)
                    p.context.add_cookies(
                        [
                            dict(name=name, value=value, url=self.live_server_url)
                            for name, value in [
                                ("sessionid", self.client.cookies["sessionid"].value),
                                ("django_language", lang),
                            ]
                        ]
                    )
                    album = self.live_server_url + f"/r/{book.pk}/memories/"
                    p.goto(album)
                    expect(p.locator("html")).to_have_attribute("lang", lang)
                    card = p.locator(".reel article").first
                    remove = card.locator("[value=check-delete]")
                    expect(remove).to_have_count(0)
                    card.locator("[value=hide]").tap()
                    remove.tap()
                    expect(p.locator(".keepsake img")).to_be_visible()
                    self.assertNotIn("TEST PRIVATE", p.inner_text("body"))
                    self.assertTrue(p.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                    p.tap("main form a.btn")
                    expect(p).to_have_url(album)
                    remove.tap()
                    confirm = p.locator("button[value=delete]")
                    if lang not in ("en", "zh-hans"):
                        expect(confirm).to_have_text(READING["Confirm deletion"][lang])
                    confirm.tap()
                    expect(p).to_have_url(album)
                    expect(p.locator(".reel article")).to_have_count(1)
                    expect(card.locator(".memory")).to_have_text(story.text)
                    self.assertEqual(
                        p.request.get(
                            self.live_server_url + item.get_absolute_url() + "image/"
                        ).status,
                        404,
                    )
                    p.context.close()


class DirectStorage(StaticLiveServerTestCase):
    def open_bucket(self):
        import logging

        from django.test import override_settings
        from moto.server import ThreadedMotoServer

        from . import media

        log = logging.getLogger("werkzeug")
        self.addCleanup(log.setLevel, log.level)
        log.setLevel(logging.ERROR)
        server = ThreadedMotoServer(ip_address="127.0.0.1", port=0, verbose=False)
        server.start()
        self.addCleanup(server.stop)
        host, port = server.get_host_and_port()
        self.assertEqual(host, "127.0.0.1")
        bucket = "private-test"
        endpoint = f"http://{host}:{port}"
        self.enterContext(
            override_settings(
                PHOTO_BUCKET=bucket,
                PHOTO_ENDPOINT=endpoint,
                PHOTO_REGION="us-east-1",
                PHOTO_STYLE="path",
                PHOTO_ACCESS_KEY="test",
                PHOTO_SECRET_KEY="test",
            )
        )
        client = media.s3()
        client.create_bucket(Bucket=bucket)
        client.put_bucket_cors(
            Bucket=bucket,
            CORSConfiguration={
                "CORSRules": [
                    dict(
                        AllowedOrigins=[self.live_server_url],
                        AllowedHeaders=["*"],
                        AllowedMethods=["PUT", "GET"],
                    )
                ]
            },
        )
        return bucket, endpoint

    def test_browser_bucket(self):
        import io

        from django.contrib.auth.models import User
        from django.test import Client
        from PIL import Image

        from . import media
        from .models import Book, Family

        cache.clear()
        user = User.objects.create_user("direct")
        family = Family.objects.create(manager=user, name="test")
        book = Book.objects.create(family=family)
        book.pages.create(number=1, doc={"title": "test"})
        self.client.force_login(user)
        bucket, endpoint = self.open_bucket()
        client = media.s3()
        with sync_playwright() as tool:
            browser = tool.chromium.launch()
            p = browser.new_page(is_mobile=True, viewport={"width": 375, "height": 812})
            p.context.add_cookies(
                [
                    {
                        "name": "sessionid",
                        "value": self.client.cookies["sessionid"].value,
                        "url": self.live_server_url,
                    }
                ]
            )
            puts = []
            posts = []

            def record(req):
                if req.method == "PUT":
                    puts.append(req.url)
                if req.method == "POST":
                    posts.append(req.post_data_buffer or b"")

            p.on("request", record)
            p.goto(self.live_server_url + f"/r/{book.pk}/memories/")
            source = io.BytesIO()
            exif = Image.Exif()
            exif[270] = "private location"
            Image.new("RGB", (2000, 1500), "orange").save(source, "JPEG", exif=exif)
            p.set_input_files(
                "[name=photos]",
                dict(name="personal.jpg", mimeType="image/jpeg", buffer=source.getvalue()),
            )
            expect(p.locator("[name=publish_memories]")).to_have_count(0)
            with p.expect_navigation(timeout=6000):
                p.locator("form:has([name=photos]) > button").click()
            browser.close()
        item = book.memories.get()
        self.assertEqual(len(puts), 2)
        self.assertEqual(len(posts), 3)
        self.assertTrue(
            all(b"personal.jpg" not in data and b"\xff\xd8" not in data for data in posts)
        )
        link = item.get_absolute_url() + "image/"
        self.assertEqual(Client().get(link).status_code, 404)
        for query, width in [("", 1440), ("?thumb=1", 480)]:
            resp = self.client.get(link + query)
            self.assertEqual(resp.status_code, 302)
            self.assertIn("no-store", resp["Cache-Control"])
            self.assertIn("X-Amz-Expires=60", resp.url)
            from urllib.request import urlopen

            self.assertTrue(resp.url.startswith(endpoint + "/"))
            with urlopen(resp.url) as response:
                body = response.read()
            self.assertNotIn(b"private location", body)
            self.assertEqual(Image.open(io.BytesIO(body)).width, width)
        self.assertIn("content-length", puts[0])
        last = media.path(item.portrait.key, "base")
        before = client.get_object(Bucket=bucket, Key=last)["Body"].read()
        client.put_object(
            Bucket=bucket,
            Key=media.path(item.portrait.key, "base", "incoming"),
            Body=b"replacement",
        )
        self.assertEqual(client.get_object(Bucket=bucket, Key=last)["Body"].read(), before)

    def test_ten_local_previews_before_private_save(self):
        import io

        from django.contrib.auth.models import User

        from .models import Family

        cache.clear()
        family = Family.objects.create(manager=User.objects.create_user("reel"), name="test")
        self.client.force_login(family.manager)
        files = []
        for index in range(10):
            out = io.BytesIO()
            Image.new("RGB", (1920, 1280), (20 * index, 10, 50)).save(out, "JPEG")
            files.append(dict(name="same.jpg", mimeType="image/jpeg", buffer=out.getvalue()))
        for engine in ("chromium", "webkit"):
            book = Book.objects.create(family=family)
            book.pages.create(number=1, doc={"title": "test"})
            with self.subTest(engine=engine):
                with sync_playwright() as tool:
                    browser = getattr(tool, engine).launch()
                    p = browser.new_page(
                        is_mobile=True, has_touch=True, viewport={"width": 360, "height": 780}
                    )
                    p.set_default_timeout(8000)
                    p.context.add_cookies(
                        [
                            dict(
                                name="sessionid",
                                value=self.client.cookies["sessionid"].value,
                                url=self.live_server_url,
                            )
                        ]
                    )
                    p.goto(self.live_server_url + f"/r/{book.pk}/memories/")
                    writes = []
                    p.on(
                        "request",
                        lambda req: (
                            writes.append(req.method) if req.method in ("POST", "PUT") else None
                        ),
                    )
                    p.evaluate("""() => {
                        const create=URL.createObjectURL.bind(URL), revoke=URL.revokeObjectURL.bind(URL);
                        const active=new Set();
                        window.stats={peak:0, sources:0};
                        URL.createObjectURL=blob=>{
                            const url=create(blob);
                            if(blob instanceof File){
                                active.add(url);stats.sources++;
                                stats.peak=Math.max(stats.peak,active.size);
                            }
                            return url;
                        };
                        URL.revokeObjectURL=url=>{active.delete(url);revoke(url)};
                    }""")
                    p.fill("textarea[name=text]", "TEST STORY")
                    field = p.locator("[name=photos]")
                    field.set_input_files(files)
                    picks = p.locator(".reel.picks img")
                    expect(picks).to_have_count(10)
                    p.wait_for_function("""() => [...document.querySelectorAll('.picks img')]
                        .every(i=>i.complete && i.naturalWidth>0)""")
                    self.assertEqual(p.evaluate("stats"), {"peak": 1, "sources": 10})
                    self.assertEqual(
                        picks.evaluate_all("imgs=>imgs.map(i=>i.naturalWidth)"), [480] * 10
                    )
                    self.assertFalse(writes)
                    p.locator(".picks button").nth(3).tap()
                    expect(picks).to_have_count(9)
                    expect(picks.last).to_have_js_property("naturalWidth", 480)
                    self.assertEqual(p.evaluate("stats.sources"), 10)
                    field.set_input_files(files + files[:1])
                    expect(p.locator("[name=photos]:invalid")).to_have_count(1)
                    expect(p.locator("textarea[name=text]")).to_have_value("TEST STORY")
                    p.locator(".clear-selection").tap()
                    expect(p.locator("[name=photos]:invalid")).to_have_count(0)
                    # Hold the first encode until after the recorder changes their mind.
                    p.evaluate("""() => {
                        const proto=HTMLCanvasElement.prototype, encode=proto.toBlob;
                        proto.toBlob=function(...args){
                            proto.toBlob=encode;
                            window.finishPhoto=()=>encode.apply(this,args);
                        };
                    }""")
                    field.set_input_files(files[:2])
                    p.wait_for_function("() => typeof finishPhoto==='function'")
                    expect(p.locator("[name=publish_memories]")).to_have_count(0)
                    save = p.locator("form:has([name=photos]) > button")
                    save.tap()
                    field.set_input_files(files[-1:])
                    p.evaluate("finishPhoto()")
                    expect(picks).to_have_count(1)
                    expect(picks.first).to_have_js_property("naturalWidth", 480)
                    expect(p.locator("[name=permission]")).to_have_count(0)
                    self.assertFalse(writes)
                    field.set_input_files(
                        [
                            *files[:9],
                            dict(name="broken.jpg", mimeType="image/jpeg", buffer=b"invalid"),
                        ]
                    )
                    save.tap()
                    expect(p.locator("form:has([name=photos]) p[role=status]")).to_contain_text(
                        "10/10"
                    )
                    self.assertFalse(writes)
                    p.locator(".picks .invalid button").tap()
                    expect(p.locator("[name=permission]")).to_have_count(0)
                    with p.expect_navigation(timeout=15000):
                        save.tap()
                    browser.close()
                self.assertEqual(book.memories.get(kind="story").text, "TEST STORY")
                self.assertEqual(book.memories.filter(kind="photo", public=False).count(), 9)

    def test_remove_one_memory_photo(self):
        import io

        from django.contrib.auth.models import User

        from . import media
        from .models import Family

        cache.clear()
        family = Family.objects.create(manager=User.objects.create_user("picks"), name="test")
        self.client.force_login(family.manager)
        bucket, endpoint = self.open_bucket()

        def photo(color):
            source = io.BytesIO()
            Image.new("RGB", (400, 280), color).save(source, "JPEG")
            return dict(name="same.jpg", mimeType="image/jpeg", buffer=source.getvalue())

        from django.test import Client

        guest = Client()
        for engine in ("chromium", "webkit"):
            with self.subTest(engine=engine):
                book = Book.objects.create(family=family)
                book.pages.create(number=1, doc={"title": "test"})
                with sync_playwright() as tool, getattr(tool, engine).launch() as browser:
                    p = browser.new_page(
                        is_mobile=True,
                        has_touch=True,
                        locale="zh-CN",
                        viewport={"width": 320, "height": 800},
                    )
                    p.set_default_timeout(3500)
                    p.context.add_cookies(
                        [
                            dict(
                                name="sessionid",
                                value=self.client.cookies["sessionid"].value,
                                url=self.live_server_url,
                            )
                        ]
                    )
                    p.goto(self.live_server_url + f"/r/{book.pk}/memories/")
                    p.fill("textarea[name=text]", "TEST STORY")
                    p.check("[name=measure]")
                    files = [photo("red"), photo("green"), photo("blue")]
                    bad = dict(name="broken.jpg", mimeType="image/jpeg", buffer=b"invalid")
                    p.set_input_files("[name=photos]", [files[0], bad, *files[1:]])
                    picks = p.locator(".reel.picks")
                    expect(picks.locator(".invalid")).to_have_count(1, timeout=1500)
                    self.assertTrue(p.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                    expect(p.locator("[name=publish_memories]")).to_have_count(0)
                    submit = p.locator("form:has([name=photos]) > button")
                    submit.tap()
                    expect(p.locator("form:has([name=photos]) p[role=status]")).to_contain_text(
                        "2/4"
                    )
                    picks.locator(".invalid button").tap()
                    expect(picks.locator("img")).to_have_count(3)
                    expect(p.locator("[name=permission]")).to_have_count(0)
                    puts = []

                    def transfer(route):
                        if route.request.method == "PUT":
                            puts.append(True)
                            if len(puts) == 3:
                                return route.abort()
                        route.continue_()

                    p.route(endpoint + "/**", transfer)
                    submit.tap()
                    expect(picks.locator(".failed")).to_have_count(1)
                    picks.locator(".failed button").tap()
                    expect(p.locator("textarea[name=text]")).to_have_value("TEST STORY")
                    expect(p.locator("[name=measure]")).to_be_checked()
                    expect(p.locator("[name=permission]")).to_have_count(0)
                    with p.expect_navigation():
                        submit.tap()
                    self.assertEqual(len(puts), 5)
                self.assertEqual(book.memories.get(kind="story").text, "TEST STORY")
                items = list(book.memories.filter(kind="measure").order_by("pk"))
                self.assertEqual(len(items), 2)
                for item, channel in zip(items, [0, 2], strict=True):
                    key = media.path(item.portrait.key, "base")
                    with media.s3().get_object(Bucket=bucket, Key=key)["Body"] as body:
                        color = Image.open(io.BytesIO(body.read())).getpixel((0, 0))
                        self.assertGreater(color[channel], 240)
                    self.assertEqual(guest.get(item.get_absolute_url() + "image/").status_code, 404)

    def test_bucket_cover_and_disk_recovery(self):
        import hashlib
        import os
        import subprocess
        import sys
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch

        from django.contrib.auth.models import User

        from ops.portable import export, restore, verify

        from . import media
        from .models import Family, Portrait

        cache.clear()
        user = User.objects.create_user("recorder")
        Family.objects.create(manager=user, name="TEST")
        self.client.force_login(user)
        bucket, endpoint = self.open_bucket()
        backup = Path(self.enterContext(TemporaryDirectory()))
        first = backup / "first"
        both = backup / "both"
        downloads = []
        base = self.live_server_url
        with sync_playwright() as pw:
            for engine in (pw.chromium, pw.webkit):
                with self.subTest(engine=engine.name), engine.launch() as browser:
                    options = dict(
                        locale="zh-CN",
                        is_mobile=True,
                        has_touch=True,
                        viewport=dict(width=360, height=800),
                    )
                    owner = browser.new_page(**options)
                    owner.set_default_timeout(6500)
                    owner.context.add_cookies(
                        [
                            dict(
                                name="sessionid",
                                value=self.client.cookies["sessionid"].value,
                                url=base,
                            )
                        ]
                    )
                    owner.route(
                        "**/seg/matting.js",
                        lambda route: route.fulfill(
                            content_type="application/javascript",
                            body="""onmessage=()=>{
                        const mask=new Uint8ClampedArray(192*192);
                        for(let i=0;i<mask.length;i++)if(i%192<90)mask[i]=255;
                        postMessage(mask);
                    }""",
                        ),
                    )
                    uploads = []
                    forms = []

                    def track(req):
                        if req.method == "PUT":
                            uploads.append(
                                req.url.startswith(endpoint + "/" + bucket + "/incoming/")
                            )
                        if req.method == "POST":
                            forms.append(b"\xff\xd8" not in (req.post_data_buffer or b""))

                    owner.on("request", track)
                    owner.goto(base + "/record/")
                    owner.click("#bring")
                    owner.fill("#raw", (Path(__file__).parent / "fixtures/direct.txt").read_text())
                    owner.tap("[name=import]")
                    owner.fill("#id_relation", "妈妈")
                    open_pride(owner)
                    owner.fill("#id_pride", "TEST!")
                    owner.click('.edit-pages a[href="#recipe"]')
                    owner.set_input_files("#id_image", Path(__file__).parent / "fixtures/family.jpg")
                    expect(owner.locator("#cover-preview.layered")).to_be_visible()
                    if engine.name == "chromium":
                        # The last variant fails after the browser has already sent the others.
                        owner.route(
                            "**/incoming/**/warm.jpg?*", lambda route: route.abort(), times=1
                        )
                        owner.click('.edit-pages a[href="#notes"]')
                        owner.tap(PRIVATE_SAVE)
                        expect(owner.locator("#save > [role=status]")).to_contain_text("重试")
                        open_pride(owner)
                        expect(owner.locator("#id_pride")).to_have_value("TEST!")
                        owner.click('.edit-pages a[href="#recipe"]')
                        expect(owner.locator("#cover-preview.layered")).to_be_visible()
                    owner.click('.edit-pages a[href="#notes"]')
                    owner.tap(PRIVATE_SAVE)
                    expect(owner.locator("#release")).to_be_visible()
                    self.assertEqual(uploads, [True] * (8 if engine.name == "chromium" else 4))
                    self.assertTrue(forms and all(forms))
                    url = owner.url
                    visitor = browser.new_page(**options)
                    self.assertEqual(visitor.request.get(url + "picture/").status, 404)
                    owner.tap("#release")
                    expect(owner.locator("[name=use_private_cover]")).to_have_count(0)
                    owner.click('.edit-pages a[href="#notes"]')
                    add_test_english(owner)
                    owner.tap(PUBLISH_RECIPE)
                    if engine.name == "chromium":
                        owner.tap(".party-close")
                    expect(owner.locator("[value=withdraw]")).to_be_visible()
                    url = owner.url
                    visitor.goto(url)
                    expect(visitor.locator(".full-photo.layered")).to_be_visible()
                    visitor.tap("#save")
                    expect(visitor.locator("#poster")).to_be_visible(timeout=8000)
                    visitor.tap("#share-close")
                    store = media.s3()
                    with patch.object(store, "get_object", wraps=store.get_object) as read:
                        if engine.name == "chromium":
                            export(first)
                        else:
                            export(both, reuse=first)
                        self.assertEqual(read.call_count, 8)
                        downloads.append({c.kwargs["Key"] for c in read.call_args_list})
                    if engine.name == "webkit":
                        owner.goto(url.split("/v/")[0] + "/memories/")
                        owner.tap("[value=hide]")
                        expect(owner.locator("[value=preview]")).to_have_count(2)
                        self.assertEqual(visitor.request.get(url + "picture/?mask=1").status, 404)
                        visitor.tap("#save")
                        expect(visitor.locator("#poster")).not_to_be_visible()
                        expect(visitor.locator("#message")).to_contain_text("刷新")

        self.assertEqual(Portrait.objects.count(), 4)
        self.assertEqual(Page.objects.filter(approved=True).count(), 2)
        self.assertEqual(
            downloads,
            [
                {media.path(page.portrait.key, part) for page in book.pages.all() for part in ("base", "warm", "thumb", "mask")}
                for book in Book.objects.order_by("pk")
            ],
        )
        with TemporaryDirectory() as folder:
            package = Path(folder) / "backup"
            recovered = Path(folder) / "recovered"
            # Withdrawing the second cover must be reflected even when no image bytes change.
            with patch.object(media, "s3", side_effect=AssertionError("unexpected bucket read")):
                export(package, reuse=both)
            verify(first)
            verify(both)
            with self.assertRaisesRegex(ValueError, "outside"):
                export(first / "nested", reuse=first)
            broken = next(first.rglob("thumb.jpg"))
            original = broken.read_bytes()
            broken.write_bytes(bytes(len(original)))
            with self.assertRaisesRegex(ValueError, "verification"):
                export(backup / "invalid", reuse=first)
            self.assertFalse((backup / "invalid").exists())
            # A later package must survive damage to its predecessor.
            verify(both)
            broken.write_bytes(original)
            verify(first)
            for image in package.rglob("*.jpg"):
                self.assertFalse(image.samefile(both / image.relative_to(package)))
            restore(package, recovered)
            self.assertEqual(len(list(package.rglob("*.jpg"))), 16)
            self.assertFalse((package / "incoming").exists())
            # Reboot the copied DB separately, with no bucket configuration.
            env = dict(
                PATH=os.environ["PATH"],
                HOME=os.environ["HOME"],
                LOCAL_DEV="1",
                DATABASE=str(recovered / "db/album.sqlite3"),
                PHOTO_ROOT=str(recovered / "media"),
            )
            subprocess.run(
                [
                    sys.executable,
                    "manage.py",
                    "shell",
                    "-v",
                    "0",
                    "-c",
                    "from kitchen.browser import check_recovered_covers; check_recovered_covers()",
                ],
                env=env,
                check=True,
            )
            for page in Page.objects.all():
                for part in ("base", "warm", "thumb", "mask"):
                    key = media.path(page.portrait.key, part)
                    with media.s3().get_object(Bucket=bucket, Key=key)["Body"] as obj:
                        self.assertEqual(
                            hashlib.sha256((recovered / "media" / key).read_bytes()).digest(),
                            hashlib.sha256(obj.read()).digest(),
                        )


class MobileCommunity(StaticLiveServerTestCase):
    def test_report_receipt_and_appeal(self):
        from datetime import timedelta

        from django.contrib.auth.models import User
        from django.utils import timezone

        from .models import Family, Steward
        from .test_discovery import BASE

        cache.clear()
        users = [User.objects.create(username=f"review{i}", is_superuser=i == 2) for i in range(3)]
        family = Family.objects.create(manager=users[0], name="TEST family")
        page = family.books.create(public=True).pages.create(number=1, doc=BASE, approved=True)
        Steward.objects.create(
            user=users[1], language="en", expires=timezone.now() + timedelta(days=1)
        )
        sessions = []
        for u in users:
            from django.test import Client

            session = Client()
            session.force_login(u)
            sessions.append(session.cookies["sessionid"].value)
        with sync_playwright() as tool:
            browser = tool.webkit.launch()
            try:

                def mobile(session=None):
                    p = browser.new_page(
                        is_mobile=True,
                        has_touch=True,
                        viewport={"width": 360, "height": 800},
                        locale="zh-CN",
                    )
                    p.set_default_timeout(5000)
                    if session:
                        p.context.add_cookies(
                            [dict(name="sessionid", value=session, url=self.live_server_url)]
                        )
                    return p

                guest = mobile()
                owner, helper, operator = map(mobile, sessions)
                guest.goto(self.live_server_url + page.get_absolute_url())
                guest.locator("details:has(textarea[name=reason]) summary").tap()
                guest.fill("textarea[name=reason]", "CONFIDENTIAL")
                guest.locator("form:has(textarea[name=reason]) button").tap()
                guest.locator('a[href="/community/receipts/"]').tap()
                expect(guest.locator("main")).to_contain_text("处理中")
                url = self.live_server_url + "/community/"
                helper.goto(url)
                expect(helper.locator("body")).not_to_contain_text("CONFIDENTIAL")
                with helper.expect_navigation():
                    helper.tap("button[value=escalate]")
                operator.goto(url)
                expect(operator.locator("main")).to_contain_text("CONFIDENTIAL")
                operator.fill("textarea[name=text]", "核对授权")
                with operator.expect_navigation():
                    operator.tap("button[value=remove]")
                guest.reload()
                expect(guest.locator("main")).to_contain_text("已下架")
                owner.goto(url)
                expect(owner.locator("main")).not_to_contain_text("CONFIDENTIAL")
                owner.locator("details:has(button[value=appeal]) > summary").tap()
                owner.fill("textarea[name=text]", "复查请求")
                with owner.expect_navigation():
                    owner.tap("button[value=appeal]")
                expect(owner.locator("main")).to_contain_text("申诉处理中")
                operator.reload()
                expect(operator.locator("main")).to_contain_text("复查请求")
                operator.fill("textarea[name=text]", "复核通过")
                with operator.expect_navigation():
                    operator.tap("button[value=clear]")
                owner.reload()
                expect(owner.locator("main")).to_contain_text("复核通过")
                self.assertEqual(
                    guest.request.get(self.live_server_url + page.get_absolute_url()).status, 404
                )
                for p in [owner, helper, operator, guest]:
                    self.assertTrue(
                        p.evaluate("document.documentElement.scrollWidth <= innerWidth")
                    )
            finally:
                browser.close()


class MobileTribute(StaticLiveServerTestCase):
    def test_check_shared_photos_before_first_download(self):
        from django.contrib.auth.models import User

        from . import media
        from .models import Family, Tribute
        from .test_discovery import BASE

        owner = Family.objects.create(manager=User.objects.create_user("keeper"), name="TEST")
        self.client.force_login(owner.manager)
        for engine in ("chromium", "webkit"):
            book = owner.books.create(public=True)
            portrait = media.fallback(owner, sample_image().read(), None)
            photo = book.memories.create(public=True, kind="photo", portrait=portrait)
            page = book.pages.create(number=1, approved=True, doc=BASE, portrait=portrait)
            Tribute.objects.create(
                page=page, enabled=True, relation="daughter", photo=photo, revision=photo.revision
            )
            with sync_playwright() as pw, getattr(pw, engine).launch() as browser:
                visitors = browser.new_context(
                    locale="en",
                    is_mobile=True,
                    has_touch=True,
                    viewport=dict(width=360, height=740),
                )
                url = self.live_server_url + page.get_absolute_url()
                reader, cook = visitors.new_page(), visitors.new_page()
                cook.goto(url + "thanks/")
                reader.goto(url + "card/")
                draft = cook.locator("footer textarea")
                cook.tap("footer summary")
                draft.fill("TEST unresolved report")
                for tab in [reader, cook]:
                    tab.evaluate("""() => {
                        window.background = hidden => {
                            Object.defineProperty(document,'hidden',{value:hidden,configurable:true});
                            document.dispatchEvent(new Event('visibilitychange'));
                        };
                    }""")
                for tab, image in [(cook, "#cook"), (reader, ".honor-photo")]:
                    expect(tab.locator(image)).to_be_visible()
                    tab.evaluate("background(true)")
                    expect(tab.locator(image)).to_be_hidden(timeout=1000)
                    tab.evaluate("background(false)")
                    expect(tab.locator(image)).to_be_visible()
                    tab.evaluate("background(true)")
                # Returning offline must not flash the old portrait or erase the report.
                visitors.set_offline(True)
                cook.evaluate("background(false)")
                expect(cook.locator("#refresh-share")).to_be_visible()
                expect(cook.locator("#cook")).to_be_hidden()
                expect(cook).to_have_title("Mama’s Recipe")
                expect(draft).to_have_value("TEST unresolved report")
                visitors.set_offline(False)
                cook.evaluate("background(true)")
                cook.evaluate("background(false)")
                expect(cook.locator("#cook")).to_be_visible()
                self.assertIn(BASE["pride"], cook.title())
                cook.evaluate("background(true)")
                # A second session withdraws only the photo, leaving both links valid.
                editor = browser.new_page()
                editor.context.add_cookies(
                    [
                        dict(
                            name="sessionid",
                            value=self.client.cookies["sessionid"].value,
                            url=self.live_server_url,
                        )
                    ]
                )
                editor.goto(self.live_server_url + f"/r/{book.pk}/memories/")
                with editor.expect_navigation():
                    editor.click("button[value=hide]")
                self.assertEqual(editor.request.get(url + "picture/?shared=1").status, 404)
                cook.evaluate("background(false)")
                expect(cook.locator("#cook")).to_be_hidden()
                expect(cook.locator("#refresh-share")).to_be_visible()
                expect(draft).to_have_value("TEST unresolved report")
                expect(cook.locator("#send")).to_be_disabled()
                reader.evaluate("background(false)")
                expect(reader.locator(".honor-photo")).to_have_count(0)
                expect(reader.locator("h1")).to_have_text(BASE["title"])
                cook.tap("#refresh-share")
                expect(cook.locator("#cook")).to_have_count(0)
                expect(cook.locator("h1")).to_contain_text(BASE["pride"])

    def test_public_long_image(self):
        from django.contrib.auth.models import User

        from . import media
        from .models import Family
        from .test_discovery import BASE

        cache.clear()
        owner = Family.objects.create(manager=User.objects.create(username="keeper"), name="TEST")
        guest = Family.objects.create(manager=User.objects.create(username="guest"), name="TEST")
        book = owner.books.create(public=True)
        words = "我妈做的就是全世界最好吃的！"
        page = book.pages.create(
            number=1, approved=True, doc={**BASE, "pride": words, "language": "zh"}
        )
        photo = book.memories.create(
            public=True, kind="photo", portrait=media.fallback(owner, sample_image().read(), None)
        )
        book.stars.add(guest)
        Note.objects.create(
            page=page, family=guest, kind="success", country="FR", result="not in the poster"
        )
        self.client.force_login(owner.manager)
        session = self.client.cookies["sessionid"].value
        url = self.live_server_url + page.get_absolute_url() + "thanks/"
        with sync_playwright() as tool:
            for engine, width in [(tool.webkit, 390), (tool.chromium, 320)]:
                browser = engine.launch()
                try:
                    config = dict(
                        is_mobile=True,
                        has_touch=True,
                        viewport={"width": width, "height": 820},
                        locale="zh-CN",
                        user_agent="Mozilla/5.0 MicroMessenger",
                    )
                    setup = browser.new_page(**config)
                    setup.context.add_cookies(
                        [dict(name="sessionid", value=session, url=self.live_server_url)]
                    )
                    setup.goto(url + "setup/")
                    setup.select_option("select[name=relation]", "daughter")
                    setup.check(f'input[name=photo][value="{photo.pk}"]')
                    with setup.expect_navigation():
                        setup.tap("button[value=preview]")
                    with setup.expect_navigation():
                        setup.tap("button[value=publish]")
                    self.assertEqual(setup.url, url)
                    p = browser.new_page(**config)
                    p.goto(url + "?utm_source=test")
                    expect(p.locator("h1")).to_have_text("我女儿说：" + words)
                    expect(p.locator("#save.make-card")).to_have_text("分享")
                    expect(p.locator("#wechat")).to_have_count(0)
                    expect(p.locator("#places,#by,.dish,.poster-picks")).to_have_count(0)
                    expect(p.locator(".recipe")).to_have_text("快来看看我的全球后援会！")
                    expect(p.locator("#likes strong")).to_have_text("1")
                    expect(p.locator("#made strong")).to_have_text("1")
                    expect(p.locator("body")).not_to_contain_text("not in the poster")
                    p.tap("#save")
                    expect(p.locator("#poster")).to_be_visible(timeout=10000)
                    self.assertTrue(p.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                    with poster_image(p) as result:
                        result.load()
                        self.assertEqual(result.format, "PNG")
                        self.assertEqual(result.width, 1080)
                        with Image.open(sample_image()) as original:
                            photo_height = min(1120, 984 * original.height / original.width)
                        self.assertGreater(result.height, photo_height + 650)
                    p.evaluate("""Object.defineProperties(navigator,{
                        share:{configurable:true,value:undefined},
                        clipboard:{configurable:true,value:undefined}
                    })""")
                    p.tap("#send")
                    expect(p.locator("#message input")).to_have_value(url)
                    self.assertTrue(p.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                    p.evaluate("""Object.defineProperty(navigator, 'share', {
                        value:async data=>{window.shared=data}
                    })""")
                    p.tap("#send")
                    self.assertEqual(list(p.evaluate("window.shared")), ["url"])
                    self.assertEqual(p.request.get(p.evaluate("window.shared.url")).status, 200)
                    # Simulate returning from another application with an existing PNG.
                    p.evaluate("""() => {
                        window.background = hidden => {
                            Object.defineProperty(document,'hidden',{value:hidden,configurable:true});
                            document.dispatchEvent(new Event('visibilitychange'));
                        };
                        window.background(true);
                    }""")
                    expect(p.locator("#output")).to_be_hidden(timeout=1200)
                    p.evaluate("background(false)")
                    expect(p.locator("#poster")).to_be_visible()
                    p.evaluate("Object.defineProperty(navigator, 'share', {value:undefined})")
                    p.evaluate("""Object.defineProperty(navigator,'clipboard',{
                        value:{writeText:()=>new Promise((resolve,reject)=>window.failLink=reject)}
                    })""")
                    p.tap("#send")
                    p.evaluate("background(true)")
                    setup.goto(url + "setup/")
                    with setup.expect_navigation():
                        setup.tap("button[value=withdraw]")
                    p.evaluate("background(false)")
                    expect(p.locator("#refresh-share")).to_contain_text("刷新")
                    expect(p.locator("#share-view")).to_be_hidden()
                    p.evaluate("failLink(new Error())")
                    expect(p.locator("#message input")).to_have_count(0)
                    expect(p.locator("#refresh-share")).to_contain_text("刷新")
                    expect(p.locator("#poster[src], #poster-next[src]")).to_have_count(0)
                    expect(p.locator("#send")).to_be_disabled()
                    self.assertEqual(p.request.get(p.evaluate("window.shared.url")).status, 404)
                    expect(p.locator("#save")).to_be_disabled()
                    expect(p.locator("#refresh-share")).to_be_visible()
                    expect(p.locator("#cook")).to_be_hidden()
                    expect(p.locator("h1")).to_be_hidden()
                finally:
                    browser.close()


class GuestInterview(StaticLiveServerTestCase):
    @override_settings(LEGACY_GUEST_PREVIEW=True)
    def test_private_draft_on_another_phone(self):
        from pathlib import Path

        from . import intake

        raw = (Path(__file__).parent / "fixtures/chatgpt-draft.txt").read_text()
        draft = json.loads(raw)
        draft["recipe"].update(pride="UNTRUSTED", story="TEST </textarea> & 🥟")
        reply = json.dumps(draft, ensure_ascii=False)
        start = self.live_server_url + "/start/"
        with sync_playwright() as pw:
            for engine in (pw.chromium, pw.webkit):
                with self.subTest(engine=engine.name), engine.launch() as browser:
                    phone = browser.new_page(
                        locale="zh-CN",
                        is_mobile=True,
                        has_touch=True,
                        viewport=dict(width=320, height=720),
                    )
                    phone.set_default_timeout(5000)
                    phone.goto(start)
                    phone.click("#bring")
                    phone.fill("#raw", reply)
                    with phone.expect_navigation():
                        phone.tap("button[name=import]")
                    expect(phone.locator("#device-copy")).to_be_visible()
                    phone.context.set_offline(True)
                    phone.tap("#device-copy summary")
                    with phone.expect_download() as download:
                        phone.tap("#draft-download")
                    item = download.value
                    self.assertEqual(item.suggested_filename, "mama-draft.txt")
                    file = item.path().read_text()
                    self.assertEqual(intake.unpack(file), intake.unpack(reply))
                    self.assertNotIn("UNTRUSTED", file)
                    phone.evaluate("Object.defineProperty(navigator,'clipboard',{value:undefined})")
                    phone.tap("#draft-copy")
                    expect(phone.locator("#draft-text")).to_have_value(file)
                    self.assertTrue(
                        phone.eval_on_selector(
                            "#draft-text", "e=>e.selectionEnd===e.value.length && !e.selectionStart"
                        )
                    )
                    self.assertTrue(
                        phone.evaluate("document.documentElement.scrollWidth<=innerWidth")
                    )
                    other = browser.new_page(locale="en", java_script_enabled=False)
                    other.goto(start)
                    other.click("#bring")
                    other.set_input_files(
                        "input[name=document]",
                        dict(
                            name=item.suggested_filename,
                            mimeType="text/plain",
                            buffer=file.encode(),
                        ),
                    )
                    other.click("button[name=import]")
                    expect(other.locator("h1")).to_have_text("团圆汤")
                    expect(other.locator("#draft-text")).to_have_value(file)
                    expect(other.locator("#id_pride")).to_have_count(0)
        self.assertFalse(Page.objects.exists())

    def test_home_invitation_stays_out_of_interview_and_export_works_in_new_tab(self):
        with sync_playwright() as pw:
            for engine in (pw.webkit, pw.chromium):
                with self.subTest(engine=engine.name), engine.launch() as browser:
                    context = browser.new_context(
                        locale="zh-CN", is_mobile=True, has_touch=True, viewport=dict(width=320, height=720)
                    )
                    context.set_default_timeout(4000)
                    context.add_init_script("""Object.defineProperty(navigator, 'clipboard', {
                        value:{writeText:async text=>window.copied=text}
                    })""")
                    page = context.new_page()
                    page.goto(self.live_server_url)
                    expect(page.locator(".dinner")).to_have_count(0)
                    expect(page.locator(".welcome blockquote")).to_have_count(1)
                    expect(page.locator(".welcome .question button")).to_have_count(0)
                    dish = page.locator(".welcome strong").inner_text()
                    self.assertIn(dish, ("红烧肉", "饺子", "番茄炒蛋"))
                    page.tap(".welcome .btn")
                    expect(page.locator("#id_username")).to_be_visible()
                    expect(page.locator("#interview-copy")).to_have_count(0)
                    page.click('a[href^="/signup/"]')
                    password = secrets.token_urlsafe(20)
                    page.fill("#id_username", f"first-{engine.name}@example.com")
                    page.fill("#id_family", "花碗")
                    page.fill("#id_password1", password)
                    page.fill("#id_password2", password)
                    page.select_option("#id_country", "CN")
                    fill_signup_code(page)
                    page.check("#id_authority")
                    page.click("form:has(#id_family) button:not([type=button])")
                    expect(page.locator(".interview-intro")).to_contain_text("拿手菜")
                    page.tap("#interview-copy")
                    prompt = page.evaluate("window.copied")
                    self.assertNotIn(dish, prompt)
                    self.assertIn("先问我今天想记录哪道菜", prompt)
                    link = self.live_server_url + "/start/#export-copy"
                    self.assertIn("复制第二步『整理菜谱』", prompt)
                    other = context.new_page()
                    other.goto(link)
                    expect(other.locator("#export-copy")).to_be_enabled()
                    other.click("#export-copy", timeout=4000)
                    expect(other.locator("#bring")).to_contain_text("下一步")

    @override_settings(LEGACY_GUEST_PREVIEW=True)
    def test_clipboard_stall_does_not_trap_interview_or_interrupt_paste(self):
        with sync_playwright() as pw:
            for engine in (pw.webkit, pw.chromium):
                with self.subTest(engine=engine.name), engine.launch() as browser:
                    p = browser.new_page(
                        locale="zh-CN",
                        is_mobile=True,
                        has_touch=True,
                        viewport=dict(width=320, height=720),
                    )
                    p.add_init_script("""Object.defineProperty(navigator, 'clipboard', {
                        value:{writeText:()=>new Promise(resolve=>window.finishCopy=resolve)}
                    })""")
                    p.goto(self.live_server_url + "/start/")
                    p.tap("#interview-copy")
                    prompt = p.locator("#interview-text")
                    expect(prompt).to_be_visible(timeout=4200)
                    self.assertTrue(
                        prompt.evaluate(
                            "el=>el.selectionStart===0 && el.selectionEnd===el.value.length && !!el.value"
                        )
                    )
                    p.evaluate("finishCopy()")
                    expect(p.locator("#interview-copy")).to_have_text("已经选好，请复制")
                    prompt.dispatch_event("copy")
                    p.tap("#export-copy")
                    p.tap("#bring")
                    p.fill("#raw", "TEST unfinished")
                    expect(p.locator("#raw")).to_be_focused()
                    expect(p.locator("#raw")).to_have_value("TEST unfinished")

    @override_settings(LEGACY_GUEST_PREVIEW=True)
    def test_return_to_guest_tab_after_signing_in_elsewhere(self):
        from pathlib import Path

        from django.contrib.auth.models import User

        from .models import Family

        cache.clear()
        password = secrets.token_urlsafe(24)
        manager = User.objects.create_user("returning", password=password)
        family = Family.objects.create(name="TEST ALBUM", manager=manager)
        fixture = Path(__file__).parent / "fixtures/chatgpt-draft.txt"
        with sync_playwright() as pw:
            for engine in (pw.webkit, pw.chromium):
                with self.subTest(engine=engine.name), engine.launch() as browser:
                    context = browser.new_context(
                        locale="zh-CN",
                        is_mobile=True,
                        has_touch=True,
                        viewport=dict(width=320, height=760),
                    )
                    p = context.new_page()
                    p.set_default_timeout(4000)
                    p.goto(self.live_server_url + "/spring/")
                    p.tap(".holiday .btn")
                    link = self.live_server_url + "/start/#export-copy"
                    self.assertIn("复制第二步『整理菜谱』", p.input_value("#interview-text"))
                    p.goto(self.live_server_url + "/")
                    p.goto(link)
                    expect(p.locator("#export-copy")).to_be_in_viewport()
                    p.click("#bring")
                    if engine.name == "webkit":
                        p.set_input_files("input[name=document]", fixture)
                    else:
                        p.fill("#raw", fixture.read_text())
                    other = context.new_page()
                    other.goto(self.live_server_url + "/login/")
                    other.fill("[name=username]", "returning")
                    other.fill("[name=password]", password)
                    other.locator("form:has([name=password]) button").last.click()
                    expect(other.locator(".album-head h1")).to_have_text("TEST ALBUM")
                    p.bring_to_front()
                    p.tap("button[name=import]")
                    expect(p.locator("h1")).to_have_text("团圆汤", timeout=2000)
                    expect(p.locator("#keep")).to_contain_text("TEST ALBUM")
                    expect(p.locator("#id_pride")).to_have_value("")
                    p.click('.edit-pages a[href="#notes"]')
                    p.tap(PRIVATE_SAVE)
                    p.wait_for_url("**/r/**")
        self.assertEqual(family.books.count(), 2)
        self.assertFalse(family.books.filter(public=True).exists())

    @override_settings(LEGACY_GUEST_PREVIEW=True)
    def test_login_elsewhere_after_guest_preview(self):
        from pathlib import Path

        from django.contrib.auth.models import User

        from .models import Family

        cache.clear()
        password = secrets.token_urlsafe(24)
        user = User.objects.create_user("reader", password=password)
        home = Family.objects.create(name="TEST ALBUM", manager=user)
        fixtures = Path(__file__).parent / "fixtures"
        raw = (fixtures / "chatgpt-draft.txt").read_text()
        with sync_playwright() as pw:
            for engine in (pw.webkit, pw.chromium):
                with self.subTest(engine=engine.name), engine.launch() as browser:
                    ctx = browser.new_context(
                        locale="zh-CN",
                        is_mobile=True,
                        has_touch=True,
                        viewport=dict(width=320, height=750),
                    )
                    p = ctx.new_page()
                    p.set_default_timeout(4000)
                    p.goto(self.live_server_url + "/start/")
                    p.click("#bring")
                    p.fill("#raw", raw)
                    p.tap("button[name=import]")
                    expect(p.locator("#keep")).to_contain_text("半小时")
                    second = ctx.new_page()
                    second.goto(self.live_server_url + "/start/")
                    second.click("#bring")
                    second.set_input_files(
                        "input[name=document]", str(fixtures / "gemini-draft.txt")
                    )
                    second.tap("button[name=import]")
                    expect(second.locator("h1")).to_have_text("厨房记忆")
                    p.bring_to_front()
                    p.tap("details:has(button[value=login]) summary")
                    p.fill("#login_password", "unsent-password")
                    if engine.name == "webkit":
                        p.route("**/start/keep/", lambda route: route.abort())
                    other = ctx.new_page()
                    other.goto(self.live_server_url + "/login/")
                    other.fill("[name=username]", user.username)
                    other.fill("[name=password]", password)
                    other.locator("form:has([name=password]) button").last.click()
                    expect(other.locator(".album-head h1")).to_have_text("TEST ALBUM")
                    p.bring_to_front()
                    p.tap('nav a[href="#keep"]')
                    if engine.name == "webkit":
                        expect(p.locator("#guest-retry")).to_be_visible()
                        expect(p.locator("h1")).to_have_text("团圆汤")
                        p.unroute("**/start/keep/")
                        p.tap("#guest-retry")
                    expect(p.locator("#guest-continue")).to_contain_text("TEST ALBUM", timeout=2000)
                    expect(p.locator("#login_password")).to_have_value("")
                    with p.expect_request(
                        lambda req: req.method == "POST" and "/start/keep/" in req.url
                    ) as sending:
                        p.tap("#guest-continue button")
                    self.assertNotIn("password", sending.value.post_data)
                    expect(p.locator("#keep")).to_contain_text("TEST ALBUM")
                    expect(p.locator("#id_pride")).to_have_value("")
                    p.tap(".publish-later > summary")
                    p.fill("#id_pride", "我家的！")
                    p.click('.edit-pages a[href="#notes"]')
                    p.tap(PRIVATE_SAVE)
                    p.wait_for_url("**/r/**")
                    second.bring_to_front()
                    second.tap('nav a[href="#keep"]')
                    expect(second.locator("#guest-continue")).to_contain_text("TEST ALBUM")
                    second.tap("#guest-continue button")
                    expect(second.locator("#id_pride")).to_have_value("")
                    expect(second.locator("h1")).to_have_text("厨房记忆")
                    second.click('.edit-pages a[href="#notes"]')
                    second.tap(PRIVATE_SAVE)
                    second.wait_for_url("**/r/**")
        self.assertEqual(home.books.count(), 4)
        for title in ("团圆汤", "厨房记忆"):
            pages = Page.objects.filter(book__family=home, doc__title=title)
            self.assertEqual(pages.count(), 2)
            for page in pages:
                self.assertEqual(page.book.memories.count(), int(title == "团圆汤"))
                self.assertFalse(page.book.memories.filter(public=True).exists())
                self.assertEqual(page.doc["pride"], "我家的！" if title == "团圆汤" else "")
        self.assertFalse(home.books.filter(public=True).exists())

    @override_settings(LEGACY_GUEST_PREVIEW=True)
    def test_guest_chat(self):
        from pathlib import Path

        cache.clear()
        fixtures = Path(__file__).parent / "fixtures"
        password = secrets.token_urlsafe(24)
        with sync_playwright() as tool:
            for signup, engine in [(True, tool.chromium), (False, tool.webkit)]:
                browser = engine.launch()
                p = browser.new_page(
                    locale="zh-CN",
                    viewport={"width": 360, "height": 780},
                    is_mobile=True,
                    has_touch=True,
                )
                p.set_default_timeout(5000)
                if signup:
                    for suffix, start in [("-zh", "请陪我给"), ("", "Help me")]:
                        p.goto(self.live_server_url + "/static/interview" + suffix + ".txt")
                        self.assertTrue(p.locator("body").inner_text().startswith(start))
                p.goto(self.live_server_url + "/start/")
                p.click("#bring")
                if signup:
                    p.context.grant_permissions(["clipboard-read", "clipboard-write"])
                    p.evaluate(
                        "(text)=>navigator.clipboard.writeText(text)",
                        (fixtures / "chatgpt-draft.txt").read_text(),
                    )
                    p.locator("#raw").press("ControlOrMeta+v")
                    expect(p.locator("#raw")).to_have_value(
                        (fixtures / "chatgpt-draft.txt").read_text()
                    )
                else:
                    p.set_input_files("input[name=document]", fixtures / "gemini-draft.txt")
                p.click("button[name=import]")
                title = "团圆汤" if signup else "厨房记忆"
                expect(p.locator("h1")).to_have_text(title)
                expect(p.locator("#id_pride")).to_have_count(0)
                p.click('nav a[href="#keep"]')
                choice = "signup" if signup else "login"
                button = f"button[value={choice}]"
                p.click(f"details:has({button}) summary")
                if signup:
                    for name, value in dict(
                        username="guest-kitchen@example.com",
                        family="Kitchen",
                        password1=password,
                        password2=password,
                    ).items():
                        p.fill("#id_" + name, value)
                    p.select_option("#id_country", "CN")
                    fill_signup_code(p)
                    p.check("#id_authority")
                else:
                    p.fill("#login_username", "guest-kitchen@example.com")
                    p.fill("#login_password", password)
                self.assertTrue(p.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                p.click(button)
                expect(p.locator("#id_pride")).to_have_value("")
                expect(p.locator("h1")).to_have_text(title)
                expect(p.locator("#keep")).to_contain_text("Kitchen")
                p.click('.edit-pages a[href="#notes"]')
                p.click(PRIVATE_SAVE)
                p.wait_for_url("**/r/**")
                browser.close()
        self.assertEqual(Page.objects.count(), 2)


class MobileReading(StaticLiveServerTestCase):
    def test_review_only_the_chosen_translation(self):
        from django.contrib.auth.models import User

        from .models import Family, Memory

        owner = User.objects.create_user("translation")
        home = Family.objects.create(name="TEST", manager=owner)
        book = Book.objects.create(family=home, public=True)
        self.client.force_login(owner)
        book.pages.create(
            number=1, doc=dict(language="zh", title="TEST", country="CN", region="浙江")
        )
        for name in ("chromium", "webkit"):
            story = Memory.objects.create(book=book, kind="story", text="测试回忆", public=True)
            with self.subTest(engine=name), sync_playwright() as pw:
                with getattr(pw, name).launch() as browser:
                    p = browser.new_page(
                        locale="zh-CN",
                        is_mobile=True,
                        has_touch=True,
                        viewport={"width": 320, "height": 720},
                    )
                    p.context.add_cookies(
                        [
                            dict(
                                name="sessionid",
                                value=self.client.cookies["sessionid"].value,
                                url=self.live_server_url,
                            )
                        ]
                    )
                    p.set_default_timeout(4000)
                    p.goto(self.live_server_url + story.get_absolute_url() + "languages/")
                    raw = p.locator("#raw")
                    file = p.locator("#reply-file")
                    reviewed = p.locator("[name=reviewed]")
                    save = p.locator("form:has(#raw) button")
                    choice = p.locator("#reply-source")
                    pasted = '{"en":["PASTED"]}'
                    uploaded = '{"en":["FILE"]}'
                    payload = dict(name="test.txt", mimeType="text/plain", buffer=uploaded.encode())
                    raw.fill(pasted)
                    file.set_input_files(payload)
                    expect(choice).to_be_visible()
                    expect(reviewed).to_have_count(0)
                    expect(save).to_be_disabled()
                    expect(raw).to_have_value(pasted)
                    choice.select_option("file")
                    expect(p.locator("#review")).to_contain_text("FILE")
                    raw.fill('{"en":["EDIT"]}')
                    choice.select_option("text")
                    expect(raw).to_have_value(pasted)
                    expect(p.locator("#review")).to_contain_text("PASTED")
                    expect(reviewed).to_have_count(0)
                    choice.select_option("file")
                    expect(p.locator("#review")).to_contain_text("EDIT")
                    choice.select_option("text")
                    file.set_input_files({**payload, "buffer": bytes([255])})
                    expect(p.locator("#file-error")).to_be_visible()
                    expect(raw).to_have_value(pasted)
                    p.evaluate("""() => { File.prototype.arrayBuffer = () =>
                        new Promise(resolve => window.finishRead = text =>
                            resolve(new TextEncoder().encode(text).buffer)) }""")
                    file.set_input_files(payload)
                    expect(save).to_be_disabled()
                    expect(p.locator("#reply-loading")).to_be_visible()
                    expect(p.locator("#file-error")).to_be_visible(timeout=13000)
                    expect(p.locator("#file-error")).to_contain_text("没读到译文")
                    expect(save).to_be_enabled()
                    p.evaluate("finishRead('late')")
                    expect(raw).to_have_value(pasted)
                    file.set_input_files(payload)
                    expect(save).to_be_disabled()
                    raw.fill('{"en":["NEW PASTE"]}')
                    p.evaluate("finishRead('bad')")
                    expect(raw).to_have_value('{"en":["NEW PASTE"]}')
                    expect(choice).to_be_hidden()
                    expect(p.locator("#file-error")).to_be_hidden()
                    self.assertTrue(p.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                    with p.expect_request(lambda r: r.method == "POST") as saved:
                        save.tap()
                    self.assertNotIn("FILE", saved.value.post_data)
                    p.wait_for_url(self.live_server_url + story.get_absolute_url())
            story.refresh_from_db()
            self.assertEqual(story.translations, {"en": ["NEW PASTE"]})

    def test_no_raw_data_controls_on_recipe(self):
        from django.contrib.auth.models import User

        from .models import Family, Memory

        family = Family.objects.create(name="TEST", manager=User.objects.create_user("copy"))
        book = Book.objects.create(family=family, public=True)
        page = Page.objects.create(
            book=book,
            number=1,
            approved=True,
            doc=dict(
                title="测试原文",
                cook="测试家人",
                country="CN",
                region="浙江",
                language="zh",
                pride="测试宣言",
                ingredients=[dict(name="样本", original="抓一小把", amount="", unit="")],
                steps=["测试 </textarea> ½"],
            ),
        )
        Memory.objects.create(book=book, kind="story", text="PRIVATE STORY")
        url = self.live_server_url + page.get_absolute_url()
        with sync_playwright() as pw:
            for engine in (pw.chromium, pw.webkit):
                with self.subTest(engine=engine.name), engine.launch() as browser:
                    p = browser.new_page(
                        locale="es-MX",
                        is_mobile=True,
                        has_touch=True,
                        viewport={"width": 320, "height": 720},
                    )
                    p.goto(url)
                    expect(p.locator("#dish")).to_contain_text("测试原文")
                    expect(p.locator("#copy, #original-text, a[href$='/export/']")).to_have_count(0)
                    self.assertNotIn("PRIVATE STORY", p.content())
                    self.assertTrue(p.evaluate("document.documentElement.scrollWidth<=innerWidth"))

    def test_letter_translation_is_independent(self):
        from django.contrib.auth.models import User

        from . import intake
        from .models import Family, Memory

        cache.clear()
        manager = User.objects.create_user("author")
        family = Family.objects.create(name="FIRST_PRIVATE_LABEL", manager=manager)
        other = Family.objects.create(
            name="SECOND_PRIVATE_LABEL", manager=User.objects.create_user("guest")
        )
        book = Book.objects.create(family=family, public=True)
        doc = intake.unpack(
            json.dumps(
                {
                    "recipe": dict(
                        title="Sample",
                        cook="NO_CREDIT",
                        language="en",
                        country="US",
                        region="Wisconsin",
                        yield_text="2 servings",
                        ingredients=["NO_MATERIAL", {"name": "Milk", "amount": "½", "unit": "l"}],
                        steps=["Test 1"],
                        cues="Unknown",
                        conditions="Unknown",
                    )
                }
            )
        )
        doc["pride"] = "NO_QUOTE"
        page = Page.objects.create(book=book, number=1, approved=True, doc=doc)
        Memory.objects.create(book=book, kind="story", text="NO_STORY", public=True)
        note = Note.objects.create(
            page=page,
            family=other,
            kind="success",
            country="FR",
            city="NO_CITY",
            result="La familia se reunió.\n¡Gracias!",
            changes="Prueba 12°C",
            practice=dict(
                actual_yield="4 personas",
                items=[
                    dict(action="swap", ref=2, name="Leche de avena", amount="1",
                         unit="l", reason="Es local")
                ],
            ),
        )
        second = Note.objects.create(page=page, family=other, kind="attempt", result="OTHER_LETTER")
        self.client.force_login(manager)
        url = self.live_server_url + page.get_absolute_url()
        link = self.live_server_url + note.get_absolute_url()
        with sync_playwright() as pw:
            for engine in (pw.chromium, pw.webkit):
                browser = engine.launch()
                p = browser.new_page(
                    locale="zh-CN",
                    viewport={"width": 360, "height": 780},
                    is_mobile=True,
                    has_touch=True,
                )
                p.set_default_timeout(4500)
                p.context.add_cookies(
                    [
                        dict(
                            name="sessionid",
                            value=self.client.cookies["sessionid"].value,
                            url=self.live_server_url,
                        )
                    ]
                )
                p.add_init_script(
                    "Object.defineProperty(window, 'Translator', {value:undefined});Object.defineProperty(navigator,'clipboard',{value:undefined})"
                )
                p.goto(url + "languages/")
                expect(p.locator("[data-copy-language=en]")).to_be_hidden()
                p.click("[data-copy-language=zh]")
                expect(p.locator("#notes")).to_be_visible()
                self.assertIn("(zh)", p.input_value("#notes"))
                self.assertNotIn("NO_STORY", p.input_value("#notes"))
                texts = json.loads(p.locator("#lines").text_content())
                self.assertTrue(
                    p.input_value("#notes").endswith("\n" + numbered_translation("zh", texts))
                )
                reply = numbered_translation("zh", ["中文 " + line for line in texts])
                p.fill("[data-reply-language=zh]", reply)
                expect(p.locator("input[name=reviewed]")).to_have_count(0)
                expect(p.locator("#review")).to_contain_text("中文 NO_QUOTE")
                p.click("form:has(#raw) button")
                expect(p).to_have_url(url)
                p = browser.new_page(
                    locale="zh-CN",
                    viewport={"width": 360, "height": 780},
                    is_mobile=True,
                    has_touch=True,
                )
                p.set_default_timeout(4500)
                p.add_init_script("Object.defineProperty(window, 'Translator', {value:undefined})")
                posted = []
                p.on("request", lambda r: posted.append(r.url) if r.method != "GET" else None)
                p.goto(url)
                self.assertNotIn("La familia", p.input_value("#reader-prompt"))
                scope = p.locator(f'[data-letter="{note.pk}"]')
                scope.scroll_into_view_if_needed()
                expect(scope.locator(".practice-diff")).to_be_hidden()
                scope.locator(".letter-detail>summary").click()
                expect(scope.locator(".practice-diff")).to_be_visible()
                scope.locator(".reading-tools details>summary").first.click()
                scope.locator("[data-copy-prompt]").click()
                prompt = p.input_value(f"#reader-prompt{note.pk}")
                for forbidden in ("NO_", "PRIVATE_LABEL", "OTHER_LETTER"):
                    self.assertNotIn(forbidden, prompt)
                payload = json.loads(prompt.splitlines()[-1])
                originals = [
                    note.result, note.changes, "2 servings", "4 personas",
                    "Milk ½ l", "Leche de avena 1 l", "Es local",
                ]
                self.assertEqual(payload["lines"], originals)
                lines = ["模拟译文", "标记 12°C", "2 份", "4 人", "牛奶 ½ l", "燕麦奶 1 l", "本地有售"]
                answer = dict(ref=payload["ref"], lines=lines)
                for bad in (
                    dict(answer, ref="wrong"),
                    dict(answer, lines=[lines[0], "标记 12°F", *lines[2:]]),
                    dict(answer, lines=[*lines[:4], "牛奶 ½ ml", *lines[5:]]),
                ):
                    p.fill(f"#reader-answer{note.pk}", json.dumps(bad))
                    p.click(f"#reader-apply{note.pk}")
                    expect(scope.locator("[role=alert]")).not_to_be_empty()
                    expect(scope.locator(".reading")).to_have_count(0)
                p.fill(f"#reader-answer{note.pk}", json.dumps(answer))
                p.click(f"#reader-apply{note.pk}")
                expect(scope.locator(".reading").first).to_have_text("模拟译文")
                expect(scope.locator(".diff-change .reading")).to_have_text(lines[4:])
                expect(scope.locator(".diff-change .source")).to_have_text(originals[4:])
                expect(p.locator(".pride .reading")).to_be_visible()
                p.click("#original")
                expect(scope.locator(".reading").first).to_be_visible()
                p.click(f"#original{note.pk}")
                expect(scope.locator(".reading").first).to_be_hidden()
                expect(p.locator(".pride .reading")).to_be_hidden()
                expect(p.locator(".pride .source")).to_be_visible()
                self.assertTrue(p.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                p.goto(link)
                expect(p.locator(".reading-tools details").first).to_be_visible()
                self.assertNotIn("模拟译文", p.locator("body").inner_text())
                standalone = json.loads(p.input_value(f"#reader-prompt{note.pk}").splitlines()[-1])
                self.assertEqual(standalone["lines"], originals)
                self.assertEqual(posted, [])
                p = browser.new_page(locale="zh-CN")
                p.add_init_script("""Object.defineProperty(window,'LanguageDetector',{value:{
                  availability:async()=>'available',create:async()=>({detect:async text=>[{detectedLanguage:"es",confidence:text.includes('OTHER')?.3:.99}],destroy(){}})}});
                  Object.defineProperty(window,'Translator',{value:{availability:async()=> 'available',create:async opts=>({translate:async text=>opts.sourceLanguage+' > '+opts.targetLanguage+' '+text,destroy(){}})}});""")
                for dest in (link, url):
                    p.goto(dest)
                    letter = p.locator(f'[data-letter="{note.pk}"]')
                    letter.scroll_into_view_if_needed()
                    expect(letter.locator(".reading").first).to_contain_text("es > zh La familia")
                    expect(letter.locator(".source").first).to_have_text(note.result)
                    expect(letter.locator(".diff-change bdi .reading")).to_have_count(0)
                    expect(p.locator(f'[data-letter="{second.pk}"] .reading')).to_have_count(0)
                p = browser.new_page(locale="zh-CN")
                p.add_init_script("""Object.defineProperty(window,'Translator',{value:{availability:()=>new Promise(()=>{})}});
                  Object.defineProperty(window,'LanguageDetector',{value:{availability:()=>new Promise(()=>{})}});""")
                p.goto(url)
                for item in [second, note]:
                    letter = p.locator(f'[data-letter="{item.pk}"]')
                    letter.scroll_into_view_if_needed()
                    expect(letter.locator("summary").first).to_be_visible(timeout=2000)
                browser.close()

    def test_new_family_captions_take_priority_while_waiting(self):
        from concurrent.futures import ThreadPoolExecutor

        from django.contrib.auth.models import User
        from django.db import connections

        from . import translations
        from .models import CoverTranslation, CoverUsage, Family

        cache.clear()
        pages = []
        for i in range(2):
            family = Family.objects.create(
                name=f"TEST {i}", manager=User.objects.create_user(f"album{i}")
            )
            pages.append(
                family.books.create(public=True).pages.create(
                    approved=True,
                    number=1,
                    doc=dict(
                        title="测试菜名",
                        pride="测试原话",
                        language="zh",
                        cook="TEST",
                        country="CN",
                        ingredients=[],
                        steps=["TEST METHOD"],
                    ),
                )
            )

        def approve(lang):
            try:
                for label, page in zip(("A", "B"), pages):
                    page.translations[lang] = [
                        f"{lang} {label} {s}" for s in translations.lines(page.doc)
                    ]
                    page.save(update_fields=["translations"])
            finally:
                connections.close_all()

        with (
            self.settings(COVER_QUEUE=True),
            sync_playwright() as pw,
            ThreadPoolExecutor(max_workers=1) as pool,
        ):
            for engine, locale in [(pw.chromium, "es"), (pw.webkit, "fr")]:
                with self.subTest(locale=locale), engine.launch() as browser:
                    p = browser.new_page(
                        locale=locale,
                        is_mobile=True,
                        has_touch=True,
                        viewport=dict(width=320, height=780),
                    )
                    with p.expect_response("**/cards/translation/?*") as lookup:
                        p.goto(self.live_server_url + "/")
                    self.assertIn(None, lookup.value.json().values())
                    pool.submit(approve, locale).result(timeout=4)
                    for label, page in zip(("A", "B"), pages):
                        card = p.locator(f'[data-page="{page.pk}"]')
                        expect(card.locator(".pride .reading")).to_have_text(
                            f"{locale} {label} 测试原话", timeout=3200
                        )
                        expect(card.locator(".card-title .reading")).to_have_text(
                            f"{locale} {label} 测试菜名"
                        )
                    expect(p.locator(".device-label")).to_have_count(0)
                    p.tap("#shelf-switch")
                    expect(p.locator(".pride .source").first).to_be_visible()
                    expect(p.locator(".pride .reading").first).to_be_hidden()
        self.assertEqual(CoverTranslation.objects.count(), 2)
        self.assertFalse(CoverUsage.objects.exists())

    def test_ready_caption_while_relationship_is_pending(self):
        from concurrent.futures import ThreadPoolExecutor

        from django.contrib.auth.models import User
        from django.db import connections

        from . import covers, translations
        from .models import CoverTranslation, CoverUsage, Family

        cache.clear()
        family = Family.objects.create(name="TEST", manager=User.objects.create_user("partial"))
        page = family.books.create(public=True).pages.create(
            number=1,
            approved=True,
            doc=dict(
                title="测试菜名",
                pride="测试原话",
                language="zh",
                country="CN",
                cook="TEST",
                relation="街角的小姨",
                ingredients=[],
                steps=["TEST METHOD"],
            ),
        )

        def deliver(locale, part):
            try:
                if part == "family":
                    page.translations[locale] = ["F " + s for s in translations.lines(page.doc)]
                    page.save(update_fields=["translations"])
                else:
                    key = (
                        covers.identity(page, locale)
                        if part == "caption"
                        else covers.role_key(page, locale)
                    )
                    ready = (
                        dict(title="TEST TITLE", pride="TEST QUOTE")
                        if part == "caption"
                        else dict(relation="TEST ROLE")
                    )
                    self.assertEqual(
                        CoverTranslation.objects.filter(pk=key).update(ready=ready, due=None), 1
                    )
            finally:
                connections.close_all()

        with (
            self.settings(COVER_QUEUE=True),
            sync_playwright() as pw,
            ThreadPoolExecutor(max_workers=1) as pool,
        ):
            for engine, locale in [(pw.chromium, "es"), (pw.webkit, "fr")]:
                with self.subTest(locale=locale), engine.launch() as browser:
                    p = browser.new_page(
                        locale=locale,
                        is_mobile=True,
                        has_touch=True,
                        viewport=dict(width=320, height=780),
                    )
                    with p.expect_response("**/cards/translation/?*"):
                        p.goto(self.live_server_url + "/")
                    pool.submit(deliver, locale, "caption").result(timeout=4)
                    expect(p.locator(".pride .reading")).to_have_text("TEST QUOTE")
                    expect(p.locator(".card-title .reading")).to_have_text("TEST TITLE")
                    expect(p.locator(".device-label")).to_have_count(1)
                    expect(p.locator(".card-role")).to_have_text("街角的小姨")
                    p.tap("#shelf-switch")
                    pool.submit(deliver, locale, "family").result(timeout=4)
                    expect(p.locator(".pride .reading")).to_have_text("F 测试原话")
                    expect(p.locator(".pride .source")).to_be_visible()
                    expect(p.locator(".device-label")).to_have_count(0)
                    pool.submit(deliver, locale, "role").result(timeout=4)
                    expect(p.locator(".card-role .reading")).to_have_text("TEST ROLE")
                    expect(p.locator(".card-role .source")).to_be_visible()
                    p.tap("#shelf-switch")
                    expect(p.locator(".pride .reading")).to_be_visible()
                    expect(p.locator(".card-title .reading")).to_have_text("F 测试菜名")
                    expect(p.locator(".device-label")).to_have_count(1)
        self.assertFalse(CoverUsage.objects.exists())

    def test_first_visit_recovers_without_duplicate_translation(self):
        from concurrent.futures import ThreadPoolExecutor
        from unittest.mock import patch

        from django.contrib.auth.models import User
        from django.db import connections

        from . import covers
        from .models import CoverUsage, Family

        family = Family.objects.create(
            name="TEST FAMILY", manager=User.objects.create_user("cover-test")
        )
        book = Book.objects.create(public=True, family=family)
        page = book.pages.create(
            number=1,
            approved=True,
            doc=dict(
                title="测试",
                cook="测试署名",
                relation="街角的小姨",
                pride="测试原话！",
                country="CN",
                region="浙江",
                language="zh",
                ingredients=[],
                steps=["PRIVATE_METHOD"],
            ),
        )
        book.memories.create(kind="story", text="PRIVATE_MEMORY")

        def work():
            try:
                return covers.run_one()
            finally:
                connections.close_all()

        with (
            self.settings(COVER_QUEUE=True, COVER_DAILY_FEN=1, COVER_RPM=2),
            sync_playwright() as pw,
            ThreadPoolExecutor(max_workers=1) as pool,
        ):
            for engine, locale in [(pw.chromium, "es"), (pw.webkit, "fr")]:
                with self.subTest(locale=locale), engine.launch() as browser:
                    options = dict(
                        locale=locale,
                        is_mobile=True,
                        has_touch=True,
                        viewport=dict(width=320, height=760),
                    )
                    first = browser.new_page(**options)
                    second = browser.new_page(**options)
                    endpoint = "**/cards/translation/?*"
                    first.route(endpoint, lambda route: route.abort(), times=1)
                    first.goto(self.live_server_url + "/")
                    expect(first.locator(".pride")).to_have_text("测试原话！")
                    with second.expect_response(endpoint, timeout=3000):
                        second.goto(self.live_server_url + family.get_absolute_url())
                    result = dict(
                        title="Ravioles Esmeralda" if locale == "es" else "Ravioles Émeraude",
                        pride=locale + " TEST!",
                        relation="Tía del barrio" if locale == "es" else "Tante du quartier",
                    )
                    with patch(
                        "kitchen.short_provider.translate",
                        return_value=(json.dumps(result), 90, 30),
                    ) as provider:
                        self.assertTrue(pool.submit(work).result(timeout=5))
                        for p in [first, second]:
                            expect(p.locator(".pride .reading")).to_have_text(
                                result["pride"], timeout=4000
                            )
                            expect(p.locator(".card-title .reading")).to_have_text(result["title"])
                            expect(p.locator(".card-role .reading")).to_have_text(
                                result["relation"]
                            )
                            expect(p.locator(".device-label")).to_be_visible()
                            p.tap("#shelf-switch")
                            expect(p.locator(".pride .source")).to_have_text("测试原话！")
                            expect(p.locator(".device-label")).to_be_hidden()
                            p.tap("#shelf-switch")
                            expect(p.locator(".pride .reading")).to_be_visible()
                        first.reload()
                        expect(first.locator(".pride .reading")).to_have_text(result["pride"])
                        expect(first.locator("[data-cover-key]")).to_have_count(0)
                        title = first.locator(".card-title .reading").inner_text()
                        role = first.locator(".card-role .reading").inner_text()
                        first.goto(self.live_server_url + "/search/")
                        first.fill("#explore input[name=q]", title)
                        first.tap(".refine summary")
                        first.fill("#explore input[name=relation]", role)
                        first.tap(".refine button")
                        expect(first.locator(".card-title .reading")).to_have_text(result["title"])
                        first.tap(".card-title .reading")
                        expect(first).to_have_url(self.live_server_url + page.get_absolute_url())
                        expect(first.locator("main")).to_contain_text("测试原话！")
                        expect(first.locator("main")).not_to_contain_text("PRIVATE_MEMORY")
                        self.assertFalse(pool.submit(work).result(timeout=5))
                        provider.assert_called_once()
                        self.assertNotIn("PRIVATE", str(provider.call_args))
                        self.assertEqual(
                            provider.call_args.args[0]["relation"], page.doc["relation"]
                        )
        self.assertEqual(CoverUsage.objects.filter(status="ok").count(), 2)

    def test_personal_translation(self):
        from django.contrib.auth.models import User

        from .models import Family, Memory

        cache.clear()
        family = Family.objects.create(name="NO_BYLINE", manager=User.objects.create_user("record"))
        book = Book.objects.create(family=family, public=True)
        page = Page.objects.create(
            book=book,
            number=1,
            approved=True,
            doc=dict(
                title="测试",
                cook="NO_NAME",
                country="CN",
                region="山东",
                language="zh",
                pride="原话",
                ingredients=[dict(name="样本", amount="NO_AMOUNT", unit="NO_UNIT")],
                steps=["测试符号 −12°C", "测试 1/2", "测试 ½ kg", "测试 1½ tsp"],
                cues="未知",
                conditions="未知",
                yield_text="NO_YIELD",
            ),
        )
        for public in (True, False):
            Memory.objects.create(
                book=book, kind="interview", text="NO_STORY" + str(public), public=public
            )
        url = self.live_server_url + page.get_absolute_url()
        from . import covers
        from .models import CoverTranslation

        CoverTranslation.objects.update_or_create(
            pk=covers.identity(page, "es"),
            defaults=dict(page=page, target="es", ready={"title": "ES 测试", "pride": "ES 原话"}),
        )
        with sync_playwright() as pw:
            for engine in [pw.chromium, pw.webkit]:
                browser = engine.launch()
                p = browser.new_page(
                    is_mobile=True, locale="es-MX", viewport={"width": 360, "height": 750}
                )
                p.set_default_timeout(4000)
                p.add_init_script("Object.defineProperty(window,'Translator',{value:undefined});")
                posted = []
                p.on("request", lambda r: posted.append(r.url) if r.method != "GET" else None)
                manual = browser.new_page(
                    java_script_enabled=False,
                    locale="es-MX",
                    is_mobile=True,
                    viewport={"width": 320, "height": 760},
                )
                manual.goto(url)
                manual.locator("details:has(#full-request) > summary").click()
                handoff = manual.input_value("#full-request")
                self.assertIn("into es", handoff)
                expect(manual.locator("#full-request")).to_be_visible()
                expect(manual.locator("#coach")).to_be_hidden()
                self.assertTrue(manual.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                manual.close()
                p.add_init_script("Object.defineProperty(navigator,'clipboard',{value:undefined});")
                p.goto(url)
                p.click("#copy-recipe")
                field = p.locator("#full-request")
                expect(field).to_be_focused()
                self.assertEqual(field.input_value(), handoff)
                self.assertTrue(
                    field.evaluate("e=>!e.selectionStart && e.selectionEnd===e.value.length")
                )
                p.locator("details:has(#full-request) > summary").click()
                p.click("#reader-tools>summary")
                prompt = p.input_value("#reader-prompt")
                self.assertIn("from zh to es.", prompt)
                self.assertIn("山东", prompt)
                self.assertNotIn("NO_AMOUNT", prompt)
                full = p.input_value("#full-request")
                for wanted in [
                    "NO_AMOUNT",
                    "NO_YIELD",
                    "NO_UNIT",
                    "山东",
                    "CN",
                    "原话",
                    "−12°C",
                ]:
                    self.assertIn(wanted, full)
                for forbidden in ["NO_STORY", "NO_BYLINE", "NO_NAME"]:
                    self.assertNotIn(forbidden, full)
                payload = json.loads(prompt.splitlines()[-1])
                self.assertIn("原话", payload["lines"])
                answer = [("ES " + s) for s in payload["lines"]]
                answer[0] = "<em>TEST</em>"
                raw = json.dumps(dict(ref=payload["ref"], lines=answer), ensure_ascii=False)
                for invalid in [
                    raw.replace("−12", "12"),
                    raw.replace("°C", "°F"),
                    raw.replace("1/2", "1:2"),
                    raw.replace("½ kg", "½ g"),
                    raw.replace("1½ tsp", "1½ tbsp"),
                    raw.replace(payload["ref"], "wrong"),
                ]:
                    p.fill("#reader-answer", invalid)
                    p.click("#reader-apply")
                    expect(p.locator("#reader-error")).not_to_be_empty()
                    expect(p.locator(".reading")).to_have_count(0)
                p.fill("#reader-answer", "Resultado\n```json\n" + raw + "\n```")
                p.click("#reader-apply")
                expect(p.locator("#story h1 .reading")).to_have_text("<em>TEST</em>")
                expect(p.locator("#story h1 em")).to_have_count(0)
                expect(p.locator(".pride .reading")).to_have_text("ES 原话")
                expect(p.locator("#recipe .ingredient strong")).to_have_text("NO_AMOUNT NO_UNIT")
                expect(p.locator(".keepsakes .reading")).to_have_count(0)
                p.click("#original")
                expect(p.locator(".pride .reading")).to_be_hidden()
                p.click("#original")
                expect(p.locator(".pride .reading")).to_be_visible()
                self.assertTrue(p.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                p.reload()
                expect(p.locator(".reading")).to_have_count(0)
                self.assertEqual(posted, [])
                p = browser.new_page(locale="es-MX")
                p.add_init_script("""Object.defineProperty(window,'Translator',{value:{
                availability:async()=>'available',create:async()=>({translate:async s=>'ES '+s,destroy(){}})}});""")
                p.goto(url)
                expect(p.locator(".pride .reading")).to_have_count(0)
                for path in ["/", family.get_absolute_url(), "/search/"]:
                    p.goto(self.live_server_url + path)
                    expect(p.locator(".pride .reading")).to_have_text("ES 原话")
                    expect(p.locator(".device-label")).to_be_visible()
                    expect(p.locator(".card-title .reading")).to_have_text("ES 测试")
                    p.click("#shelf-switch")
                    expect(p.locator(".pride .reading")).to_be_hidden()
                    expect(p.locator(".pride .source")).to_be_visible()
                    p.click("#shelf-switch")
                    expect(p.locator(".card-title .reading")).to_be_visible()
                browser.close()
        page.refresh_from_db()
        self.assertEqual(page.translations, {})


class InterruptedSave(StaticLiveServerTestCase):
    def test_lost_responses(self):
        from pathlib import Path

        from django.contrib.auth.models import User

        from .models import Family, Memory, Portrait

        cache.clear()
        user = User.objects.create_user("recorder")
        Family.objects.create(manager=user, name="Home")
        self.client.force_login(user)
        text = (Path(__file__).parent / "fixtures/chatgpt-draft.txt").read_text()
        with sync_playwright() as pw:
            for engine in (pw.chromium, pw.webkit):
                browser = engine.launch()
                p = browser.new_page(
                    locale="zh-CN", is_mobile=True, viewport={"width": 360, "height": 760}
                )
                p.set_default_timeout(5500)
                p.context.add_cookies(
                    [
                        dict(
                            name="sessionid",
                            value=self.client.cookies["sessionid"].value,
                            url=self.live_server_url,
                        )
                    ]
                )
                p.goto(self.live_server_url + "/record/")
                p.click("#bring")
                p.fill("#raw", text)
                p.click("button[name=import]")
                open_pride(p)
                p.fill("#id_pride", "我亲手写的")
                p.set_input_files(
                    "#id_image",
                    dict(name="family.jpg", mimeType="image/jpeg", buffer=sample_image().read()),
                )
                # Real HTTP requests reach Django. Lose the response independently
                # at allocation, byte verification and the final database commit.
                p.evaluate("""() => {
                  const realFetch=window.fetch;
                  const lost=new Set();
                  window.attempts=[];
                  window.fetch=async (url, options)=>{
                    const data=options.body;
                    const kind=data.has("sizes")?"reserve":data.has("key")?"verify":"save";
                    window.attempts.push(kind);
                    const result=await realFetch(url,options);
                    if (result.ok && !lost.has(kind)) {
                      lost.add(kind);
                      await result.text();
                      throw new TypeError("simulated radio loss");
                    }
                    return result;
                  };
                }""")
                save = p.locator(PRIVATE_SAVE)
                for index in range(3):
                    save.click()
                    expect(p.locator("#save > [role=status]").last).to_contain_text(
                        "还没收到" if index == 2 else "请重试"
                    )
                    p.wait_for_function(
                        "(n)=>window.attempts.length===n && !document.querySelector('#id_image').disabled",
                        arg=[1, 3, 5][index],
                    )
                    expect(p.locator("#id_pride")).to_have_value("我亲手写的")
                self.assertEqual(
                    p.evaluate("window.attempts"),
                    ["reserve", "reserve", "verify", "reserve", "save"],
                )
                save.click()
                p.wait_for_url("**/r/**")
                expect(p.locator(".full-photo img")).to_be_visible()
                browser.close()
        self.assertEqual(Book.objects.count(), 2)
        self.assertEqual(Page.objects.count(), 2)
        self.assertEqual(Portrait.objects.filter(state="claimed").count(), 2)
        self.assertEqual(Portrait.objects.count(), 2)
        self.assertEqual(Memory.objects.filter(public=False).count(), 4)

    def test_expired_login_preserves_preview(self):
        from pathlib import Path

        from django.contrib.auth.models import User

        from .models import Family, Portrait

        cache.clear()
        password = secrets.token_urlsafe(24)
        user = User.objects.create_user("manager", password=password)
        Family.objects.create(manager=user, name="Home")
        self.client.force_login(user)
        text = (Path(__file__).parent / "fixtures/chatgpt-draft.txt").read_text()
        with sync_playwright() as pw:
            for engine, photo in [(pw.chromium, False), (pw.webkit, True)]:
                browser = engine.launch()
                p = browser.new_page(
                    is_mobile=True, locale="zh-CN", viewport={"width": 360, "height": 780}
                )
                p.context.add_cookies(
                    [
                        dict(
                            name="sessionid",
                            value=self.client.cookies["sessionid"].value,
                            url=self.live_server_url,
                        )
                    ]
                )
                p.set_default_timeout(5000)
                p.goto(self.live_server_url + "/record/")
                p.click("#bring")
                p.fill("#raw", text)
                p.click("button[name=import]")
                open_pride(p)
                p.fill("#id_pride", "手写留在这里")
                if photo:
                    p.set_input_files(
                        "#id_image",
                        dict(
                            name="family.jpg", mimeType="image/jpeg", buffer=sample_image().read()
                        ),
                    )
                p.context.clear_cookies()
                save = p.locator(PRIVATE_SAVE)
                save.click()
                expect(p.locator("#resume-login")).to_be_visible()
                p.fill("#resume-login [name=username]", user.username)
                p.fill("#resume-login [name=password]", password)
                p.click("#resume-login button")
                expect(p.locator("#resume-login")).to_be_hidden()
                expect(p.locator("#resume-login [name=password]")).to_have_value("")
                expect(p.locator("#id_pride")).to_have_value("手写留在这里")
                save.click()
                p.wait_for_url("**/r/**")
                expect(p.locator(".pride")).to_have_text("手写留在这里")
                browser.close()
        self.assertEqual(Page.objects.count(), 2)
        self.assertEqual(Portrait.objects.filter(state="claimed").count(), 1)

    def test_selection_before_preview_script(self):
        from pathlib import Path

        from django.contrib.auth.models import User

        from .models import Family

        cache.clear()
        user = User.objects.create_user("early")
        Family.objects.create(manager=user, name="Home")
        self.client.force_login(user)
        text = (Path(__file__).parent / "fixtures/chatgpt-draft.txt").read_text()
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            p = browser.new_page(is_mobile=True, viewport={"width": 375, "height": 820})
            p.context.add_cookies(
                [
                    dict(
                        name="sessionid",
                        value=self.client.cookies["sessionid"].value,
                        url=self.live_server_url,
                    )
                ]
            )
            p.goto(self.live_server_url + "/record/")
            p.click("#bring")
            p.fill("#raw", text)
            p.route(
                "**/static/album.js*",
                lambda route: route.fulfill(content_type="application/javascript", body=""),
                times=1,
            )
            p.click("button[name=import]")
            p.set_input_files(
                "#id_image",
                dict(name="family.jpg", mimeType="image/jpeg", buffer=sample_image().read()),
            )
            expect(p.locator(".upload-preview")).to_have_count(0)
            p.add_script_tag(url="/static/album.js?delayed=1")
            expect(p.locator(".upload-preview")).to_be_visible(timeout=2000)
            p.set_input_files("#id_image", [])
            expect(p.locator(".upload-preview")).to_be_hidden()
            browser.close()


class ParallelAlbum(StaticLiveServerTestCase):
    def test_private_album_session(self):
        from concurrent.futures import ThreadPoolExecutor
        from http.client import HTTPConnection
        from urllib.parse import urlparse

        from django.contrib.auth.models import User

        from . import media
        from .models import Family

        owner = Family.objects.create(manager=User.objects.create_user("parallel"), name="Home")
        book = Book.objects.create(family=owner)
        portrait = media.fallback(owner, sample_image().read(), None)
        link = book.memories.create(kind="photo", portrait=portrait).get_absolute_url() + "image/"
        self.client.force_login(owner.manager)
        headers = {"Cookie": "sessionid=" + self.client.cookies["sessionid"].value}
        url = urlparse(self.live_server_url)

        def visit(authenticated):
            conn = HTTPConnection(url.hostname, url.port, timeout=10)
            try:
                conn.request("GET", link, headers=headers if authenticated else {})
                response = conn.getresponse()
                response.read()
                self.assertEqual(response.status, 200 if authenticated else 404)
                self.assertNotIn("Max-Age=0", response.getheader("Set-Cookie", ""))
            finally:
                conn.close()

        with ThreadPoolExecutor(max_workers=5) as pool:
            list(pool.map(visit, [True, True, False, True, True] * 12))


class AcrossTables(StaticLiveServerTestCase):
    def test_star_then_find_in_my_album(self):
        from .tests import Journey

        Journey.setUp(self)
        Journey.save(self, image=sample_image())
        Journey.publish(self)
        self.p.book.memories.filter(kind="photo").update(public=True)
        for engine, lang, script in [("chromium", "zh-CN", True), ("webkit", "de", False)]:
            with self.subTest(engine=engine):
                with sync_playwright() as pw, getattr(pw, engine).launch() as browser:
                    page = browser.new_page(
                        locale=lang,
                        is_mobile=True,
                        has_touch=True,
                        java_script_enabled=script,
                        viewport=dict(width=320, height=660),
                    )
                    page.context.add_cookies(
                        [
                            dict(
                                name="sessionid",
                                value=self.guest.cookies["sessionid"].value,
                                url=self.live_server_url,
                            )
                        ]
                    )
                    page.set_default_timeout(4000)
                    page.goto(self.live_server_url + self.url)
                    page.tap("#star button")
                    expect(page.locator("#star button")).to_have_attribute("aria-pressed", "true")
                    page.goto(self.live_server_url + "/mine/")
                    page.tap(".account-link")
                    page.tap('.account-menu a[href="/mine/stars/"]')
                    expect(page.locator(".moment img")).to_be_visible()
                    expect(page.locator(".pride")).to_contain_text(self.form["pride"])
                    page.tap(".moment")
                    expect(page.locator("#star button")).to_have_attribute("aria-pressed", "true")
                    page.goto(self.live_server_url + "/mine/stars/")
                    page.tap(".saved-entry button")
                    expect(page.locator(".saved-entry")).to_have_count(0)
                self.assertFalse(self.p.book.stars.exists())

    def test_remove_sent_letter_without_source(self):
        from django.contrib.auth.models import User

        from .locales import READING
        from .models import Family

        sender = Family.objects.create(manager=User.objects.create_user("sender"), name="TEST")
        home = Family.objects.create(manager=User.objects.create_user("cook"), name="OTHER FAMILY")
        book = Book.objects.create(public=False, family=home)
        recipe = book.pages.create(number=1, approved=False, doc={"title": "PRIVATE RECIPE"})
        self.client.force_login(sender.manager)
        for engine, lang, script in [("chromium", "es", True), ("webkit", "de", False)]:
            with self.subTest(engine=engine):
                note = recipe.notes.create(family=sender, kind="attempt", result="TEST" + "a" * 200)
                with sync_playwright() as pw, getattr(pw, engine).launch() as browser:
                    p = browser.new_page(
                        locale=lang,
                        is_mobile=True,
                        has_touch=True,
                        java_script_enabled=script,
                        viewport=dict(width=320, height=640),
                    )
                    p.context.add_cookies(
                        [
                            dict(
                                name="sessionid",
                                value=self.client.cookies["sessionid"].value,
                                url=self.live_server_url,
                            )
                        ]
                    )
                    p.set_default_timeout(4000)
                    p.goto(self.live_server_url + "/mine/")
                    p.tap(".account-link")
                    p.tap('.account-menu a[href="/inbox/"]')
                    p.tap('main a[href="/inbox/sent/"]')
                    area = p.locator(".sent-letter")
                    expect(area).to_contain_text("TEST")
                    expect(area.locator("a")).to_have_count(0)
                    self.assertNotIn("PRIVATE RECIPE", p.content())
                    self.assertNotIn("OTHER FAMILY", p.content())
                    expect(area.locator("button")).to_be_hidden()
                    area.locator("summary").tap()
                    expect(area.locator("button")).to_have_text(READING["Confirm deletion"][lang])
                    self.assertTrue(p.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                    expect(area.locator("button")).to_be_visible()
                    area.locator("button").tap()
                    expect(p.locator(".sent-letter")).to_have_count(0)
                self.assertFalse(Note.objects.filter(pk=note.pk).exists())

    def test_follow_original_step_while_cooking(self):
        from django.contrib.auth.models import User

        from .models import Family

        owner = User.objects.create_user("reference")
        home = Family.objects.create(manager=owner, name="TEST")
        book = Book.objects.create(public=True, family=home)
        recipe = book.pages.create(
            number=1,
            approved=True,
            doc=dict(
                title="TEST",
                cook="TEST",
                pride="TEST",
                country="CN",
                region="浙江",
                language="zh",
                ingredients=[dict(name="样本", amount="一碗", unit="")],
                conditions="花碗",
                yield_text="两人份",
                substitutes="待确认",
                steps=["测试步骤一", "测试步骤二", "测试步骤三"],
            ),
        )
        url = self.live_server_url + recipe.get_absolute_url()
        with sync_playwright() as pw:
            for engine in (pw.chromium, pw.webkit):
                with self.subTest(engine=engine.name), engine.launch() as browser:
                    context = browser.new_context(
                        locale="zh-CN",
                        is_mobile=True,
                        has_touch=True,
                        viewport={"width": 320, "height": 640},
                    )
                    p = context.new_page()
                    p.set_default_timeout(4000)
                    p.goto(url)
                    links = p.evaluate("""JSON.parse(document.querySelector(
                        'script[type="application/ld+json"]').textContent).recipeInstructions.map(s=>s.url)""")
                    self.assertEqual(links, [url + f"#step-{n}" for n in (1, 2, 3)])
                    p.tap(".ingredient strong")
                    p.tap("#one-step")
                    p.goto(links[2])
                    expect(p.locator("#step-3")).to_be_in_viewport(timeout=1500)
                    expect(p.locator("#step-count")).to_have_text("3 / 3")
                    expect(p.locator(".ingredient input")).to_be_checked()
                    p.tap("#back-step")
                    p.reload()
                    expect(p.locator("#step-2")).to_be_in_viewport()
                    expect(p.locator(".ingredient input")).to_be_checked()
                    p.goto(links[0])
                    expect(p.locator("#step-1")).to_be_in_viewport()
                    p.go_back()
                    expect(p.locator("#step-2")).to_be_in_viewport()
                    fresh = p.context.new_page()
                    fresh.goto(links[2])
                    expect(fresh.locator("#step-3")).to_be_in_viewport()
                    expect(fresh.locator("#steps li:visible")).to_have_count(3)
                    expect(fresh.locator(".ingredient input")).not_to_be_checked()
                    fresh.tap("#one-step")
                    expect(fresh.locator("#step-count")).to_have_text("3 / 3")
                    fresh.tap("#one-step")
                    text = fresh.locator("#recipe").inner_text()
                    for label in ("花碗", "两人份", "待确认"):
                        self.assertLess(text.index(label), text.index("测试步骤一"))

    def test_cook_and_return(self):
        from django.contrib.auth.models import User

        from .models import Family

        cache.clear()
        owner = User.objects.create_user("test-cook")
        family = Family.objects.create(manager=owner, name="菜谱样本")
        book = Book.objects.create(public=True, family=family)
        first = Page.objects.create(
            book=book,
            approved=True,
            number=1,
            doc=dict(
                title="家庭测试",
                cook="家人",
                country="CN",
                region="浙江",
                language="zh",
                pride="手写测试",
                ingredients=[dict(name=f"物品{n}", amount="未知", unit="") for n in range(20)],
                steps=["第一步待确认", "第二步待确认"],
                cues="未知",
                conditions="未知",
                unknown="待问家人",
            ),
        )
        Page.objects.create(book=book, approved=True, number=2, doc={**first.doc, "title": "新版"})
        self.client.force_login(owner)
        url = self.live_server_url + first.get_absolute_url()
        with sync_playwright() as pw:
            for engine, mode in [(pw.chromium, "success"), (pw.webkit, "attempt")]:
                browser = engine.launch()
                context = browser.new_context(
                    is_mobile=True, locale="es-MX", viewport={"width": 360, "height": 760}
                )
                p = context.new_page()
                p.set_default_timeout(6000)
                p.goto(url)
                p.click(".method-link")
                expect(p.locator("#recipe")).to_contain_text("待问家人")
                p.click(".ingredient strong")
                expect(p.locator(".ingredient input").first).to_be_checked()
                p.click("#one-step")
                expect(p.locator("#steps li:visible")).to_have_text("第一步待确认")
                p.click("#forward-step")
                expect(p.locator("#steps li:visible")).to_have_text("第二步待确认")
                # A phone may reload this tab while the cook checks another app.
                current = p.url
                self.assertEqual(
                    p.evaluate("history.state.cooking"),
                    dict(
                        version=first.get_absolute_url(),
                        checked=[0],
                        index=1,
                        single=True,
                        atStep=True,
                    ),
                )
                # Reproduce a webview applying #recipe after the first restore callback.
                p.add_init_script("""document.addEventListener("DOMContentLoaded", ()=>{
                  window.addEventListener("pageshow", ()=>{
                    if (location.hash !== "#recipe") return;
                    requestAnimationFrame(()=>{
                      document.querySelector("#recipe").scrollIntoView();
                      document.querySelector("#recipe").dataset.lateAnchor = "applied";
                    });
                  }, {once:true});
                })""")
                p.reload()
                expect(p.locator("#recipe")).to_have_attribute("data-late-anchor", "applied")
                expect(p.locator(".ingredient input").first).to_be_checked()
                expect(p.locator("#steps li:visible")).to_have_text("第二步待确认")
                expect(p.locator("#step-count")).to_have_text("2 / 2")
                expect(p.locator("#step-2")).to_be_in_viewport()
                self.assertEqual(p.locator(".ingredient input:checked").count(), 1)
                expect(p).to_have_url(current)
                p.locator("#recipe").evaluate("el=>el.scrollIntoView()")
                p.evaluate(
                    "() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))"
                )
                self.assertFalse(p.evaluate("history.state.cooking.atStep"))
                p.reload()
                expect(p.locator("#step-2")).not_to_be_in_viewport()
                expect(p.locator("#step-count")).to_have_text("2 / 2")
                shared = p.context.new_page()
                shared.goto(current)
                expect(shared.locator(".ingredient input").first).not_to_be_checked()
                expect(shared.locator("#steps li:visible")).to_have_count(2)
                # The latest-version URL first resolves to v1, then to real v2.
                latest = self.live_server_url + book.get_absolute_url()
                shared.route(
                    latest, lambda route: route.fulfill(response=route.fetch(url=url)), times=1
                )
                shared.goto(latest)
                expect(shared.locator("#dish")).to_contain_text("家庭测试")
                shared.click(".ingredient strong")
                shared.click("#one-step")
                shared.click("#forward-step")
                shared.reload()
                expect(shared.locator("#dish")).to_contain_text("新版")
                expect(shared.locator(".ingredient input").first).not_to_be_checked()
                expect(shared.locator("#steps li:visible")).to_have_count(2)
                shared.evaluate(
                    "() => { history.replaceState=()=>{throw new Error('unavailable')}; }"
                )
                shared.click(".ingredient strong")
                shared.click("#one-step")
                shared.click("#forward-step")
                expect(shared.locator("#steps li:visible")).to_have_text("第二步待确认")
                expect(shared.locator(".ingredient input").first).to_be_checked()
                shared.close()
                p.click("#back-step")
                p.click("#one-step")
                expect(p.locator("#steps li:visible")).to_have_count(2)
                p.click("#one-step")
                p.click("#forward-step")
                p.click("#after-steps")
                p.click('#write a[href^="/login/"]')
                p.click('.account a[href^="/signup/"]')
                password = secrets.token_urlsafe(24)
                for key, val in dict(
                    username=f"{mode}@example.com",
                    password1=password,
                    password2=password,
                    family="TEST " + mode,
                ).items():
                    field = p.locator("#id_" + key)
                    field.focus()
                    field.fill(val)
                    field.blur()
                p.select_option("#id_country", "CN")
                fill_signup_code(p)
                p.check("#id_authority")
                p.click(".account form button:not([type=button])")
                expect(p).to_have_url(url + "?write=1#write")
                expect(p.locator("#id_kind")).to_have_value("")
                expect(p.locator("#id_result")).to_be_visible()
                p.select_option("#id_kind", mode)
                p.fill("#id_result", "Carta de prueba")
                self.assertTrue(p.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                p.click("button[value=note]")
                letter = p.locator("[id^=letter-]").filter(has_text="TEST " + mode)
                expect(letter).to_be_visible()
                link = letter.locator(".permalink").get_attribute("href")
                cook = browser.new_page(locale="zh-CN")
                cook.context.add_cookies(
                    [
                        dict(
                            name="sessionid",
                            value=self.client.cookies["sessionid"].value,
                            url=self.live_server_url,
                        )
                    ]
                )
                cook.goto(self.live_server_url + link)
                cook.click("button[value=thanks]")
                expect(cook.locator(".family-thanks")).to_be_visible()
                p.goto(self.live_server_url + "/inbox/")
                p.click('main a[href="/inbox/sent/"]')
                expect(p.locator(".sent-letter a")).to_be_visible()
                p.click(".sent-letter a")
                expect(p.locator(".family-thanks")).to_be_visible()
                browser.close()
        self.assertEqual(first.notes.filter(thanked_at__isnull=False).count(), 2)
        self.assertFalse(book.latest.notes.exists())


class MobileAdaptation(StaticLiveServerTestCase):
    def test_fork_with_interview(self):
        from django.contrib.auth.models import User

        from . import intake
        from .models import Family

        cache.clear()
        first = Family.objects.create(
            manager=User.objects.create_user("first"), name="测试一号家庭"
        )
        book = Book.objects.create(family=first, public=True)
        source = intake.unpack(
            json.dumps(
                {
                    "recipe": dict(
                        title="测试小碗",
                        cook="测试大厨",
                        country="CN",
                        region="浙江",
                        language="zh",
                        ingredients=[dict(name="测试材料", amount="一点儿", unit="")],
                        steps=["演示动作"],
                        cues="未知",
                        conditions="未知",
                    )
                }
            )
        )
        source["pride"] = "SOURCE PRIDE"
        page = Page.objects.create(book=book, number=1, doc=source, approved=True)
        for engine in ("chromium", "webkit"):
            user = User.objects.create_user(engine)
            other = Family.objects.create(manager=user, name="测试二号家庭")
            self.client.force_login(user)
            with sync_playwright() as pw:
                browser = getattr(pw, engine).launch()
                p = browser.new_page(
                    is_mobile=True,
                    has_touch=True,
                    locale="zh-CN",
                    viewport={"width": 360, "height": 780},
                )
                p.context.add_cookies(
                    [
                        dict(
                            name="sessionid",
                            value=self.client.cookies["sessionid"].value,
                            url=self.live_server_url,
                        )
                    ]
                )
                p.set_default_timeout(4500)
                p.goto(self.live_server_url + page.get_absolute_url())
                p.click('a[href^="/fork/"]')
                expect(p.locator("#interview-copy")).to_be_visible()
                expect(p.locator("#id_ingredients")).to_have_count(0)
                self.assertTrue(p.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                prompt = p.locator("#interview-text").input_value()
                self.assertIn("演示动作", prompt)
                self.assertNotIn("SOURCE PRIDE", prompt)
                self.assertNotIn("测试大厨", prompt)
                p.click("#bring")
                p.fill("#raw", '{"recipe":{"title":"测试"')
                p.click("button[name=import]")
                expect(p.locator('[data-copy-prompt="repair-text"]')).to_be_visible()
                p.fill(
                    "#raw",
                    json.dumps(
                        {"recipe": {**source, "cook": "另一位大厨", "steps": ["测试动作二"]}}
                    ),
                )
                p.click("button[name=import]")
                expect(p.locator(".revision")).to_contain_text("测试动作二")
                p.fill("#id_relation", "妈妈")
                open_pride(p)
                expect(p.locator("#id_pride")).to_have_value("")
                p.fill("#id_pride", "测试亲笔")
                sample_cover(p)
                p.click('.edit-pages a[href="#notes"]')
                add_test_english(p)
                p.click(PUBLISH_RECIPE)
                p.click(".party-close")
                expect(p.locator(".credit a")).to_have_attribute(
                    "href", self.live_server_url + page.get_absolute_url()
                )
                p.click("button[value=propose]")
                expect(p.locator(".notice.success")).to_contain_text("第 1 版")
                browser.close()
            draft = other.books.get()
            self.assertEqual(draft.parent, page)
            self.assertEqual(draft.latest.doc["pride"], "测试亲笔")
            self.assertEqual(draft.proposal, draft.latest)


class MobileSearch(StaticLiveServerTestCase):
    def test_search_filters_and_discovery(self):
        from django.contrib.auth.models import User

        from .models import Family

        family = Family.objects.create(name="测试家庭", manager=User.objects.create_user("search"))
        book = Book.objects.create(family=family, public=True)
        doc = dict(
            title="测试饺子",
            cook="小梅",
            country="CN",
            region="四川",
            language="zh",
            pride="手写测试",
            ingredients=[dict(name="番茄", amount="", unit="")],
            steps=["测试"],
            cues="未知",
            conditions="未知",
            festivals=["春节"],
            relation="妈妈",
        )
        page = Page.objects.create(book=book, number=1, approved=True, doc=doc)
        for i in range(19):
            Page.objects.create(
                book=Book.objects.create(family=family, public=True),
                number=1,
                approved=True,
                doc={**doc, "title": f"TEST {i}", "region": "广东", "festivals": []},
            )
        for country, region in [("IQ", ""), ("US", "US-WV")]:
            Page.objects.create(
                book=Book.objects.create(family=family, public=True),
                number=1,
                approved=True,
                doc={**doc, "country": country, "region": region, "ingredients": [], "festivals": []},
            )
        with sync_playwright() as pw:
            for engine, lang in [(pw.chromium, "zh-CN"), (pw.webkit, "es-MX")]:
                browser = engine.launch()
                p = browser.new_page(
                    viewport={"width": 360, "height": 760},
                    locale=lang,
                    is_mobile=True,
                    has_touch=True,
                )
                p.set_default_timeout(4500)
                p.goto(self.live_server_url + "/")
                p.fill("input[name=q]", "tomatto")
                p.press("input[name=q]", "Enter")
                expect(p.locator(".snapshot")).to_have_count(18)
                expect(p.locator(".explore small")).to_be_visible()
                p.click(".turnpage a")
                expect(p.locator(".snapshot")).to_have_count(2)
                expect(p.locator("input[name=q]")).to_have_value("tomatto")
                p.click(".refine summary")
                for key, word in dict(
                    relation="madre", festival="lunar new year", region="sichuan", country="China"
                ).items():
                    p.fill(f"input[name={key}]", word)
                p.click(".refine button")
                expect(p.locator(".snapshot")).to_have_count(1)
                expect(p.locator(".active-filters")).to_contain_text("sichuan")
                expect(p.locator(".filters")).to_be_hidden()
                p.click(".refine summary")
                self.assertGreater(p.locator("input[name=title]").bounding_box()["width"], 140)
                self.assertTrue(p.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                p.click(".refine summary")
                p.click(".dice")
                expect(p).to_have_url(self.live_server_url + page.get_absolute_url())
                p.click(".tag-links a[href*=festival]")
                expect(p.locator(".snapshot")).to_have_count(1)
                expect(p.locator("input[name=festival]")).to_have_value("春节")
                p.click(".refine summary")
                p.fill("input[name=festival]", "")
                p.fill("input[name=country]", "Iran")
                p.click(".refine button")
                expect(p.locator(".snapshots .empty")).to_be_visible()
                expect(p.locator(".dice")).to_have_count(0)
                expect(p.locator(".filters")).to_be_visible()
                p.fill("input[name=country]", "USA")
                p.fill("input[name=region]", "Virginia")
                p.click(".refine button")
                expect(p.locator(".snapshots .empty")).to_be_visible()
                expect(p.locator(".dice")).to_have_count(0)
                expect(p.locator(".filters")).to_be_visible()
                p.fill("input[name=region]", "West Virginia")
                p.click(".refine button")
                expect(p.locator(".snapshot")).to_have_count(1)
                browser.close()


class PosterQR(StaticLiveServerTestCase):
    """Decode the actual PNGs. A reserved host is served entirely inside the test."""

    def test_two_voices(self):
        import io
        import json
        from urllib.parse import urlsplit

        import zxingcpp
        from django.contrib.auth.models import User
        from django.test import Client

        from . import media
        from .models import Family, Note, Tribute
        from .test_discovery import BASE

        family = Family.objects.create(
            manager=User.objects.create(username="poster"), name="小满家"
        )
        book = family.books.create(public=True)
        photo = book.memories.create(
            public=True, kind="photo", portrait=media.fallback(family, sample_image().read(), None)
        )
        quote = "我爸做的红烧肉，全世界最好吃！"
        page = book.pages.create(
            number=1,
            approved=True,
            portrait=photo.portrait,
            doc={
                **BASE,
                "steps": ["抖开", "包起", "捏紧"],
                "highlights": ["抖开", "包起", "捏紧"],
                "pride": quote,
                "cook": "王师傅",
                "relation": "老师",
                "language": "zh",
            },
        )
        Tribute.objects.create(
            page=page, enabled=True, relation="student", photo=photo, revision=photo.revision
        )
        site = "https://album.example.org"
        # Pre-render the dynamic endpoints, including the production QR generator.
        routes = {}
        with self.settings(ALLOWED_HOSTS=["album.example.org"]):
            client = Client(HTTP_HOST="album.example.org", HTTP_ACCEPT_LANGUAGE="zh-CN")
            for mode in ("card", "thanks"):
                path = page.get_absolute_url() + mode + "/"
                for query in ("?lang=en", "?lang=en&art=1"):
                    response = client.get(path + query, secure=True)
                    self.assertEqual(response.status_code, 200)
                    routes[site + path + query] = (response["Content-Type"], response.content)
                info = json.loads(routes[site + path + "?lang=en&art=1"][1])["content"]
                photo_response = client.get(info["photo"], secure=True)
                routes[site + info["photo"]] = ("image/jpeg", photo_response.content)

            # Save fresh public projections as a real second household reacts, then
            # switch the responses without reloading the open family page.
            other = Family.objects.create(
                manager=User.objects.create_user("tester"), name="Visitor"
            )
            art = page.get_absolute_url() + "thanks/?lang=en&art=1"
            versions = [routes[site + art][1]]
            book.stars.add(other)
            versions.append(client.get(art, secure=True).content)
            Note.objects.create(
                page=page,
                family=other,
                kind="success",
                result="TEST",
                country="FR",
                share_origin=True,
            )
            versions.append(client.get(art, secure=True).content)
            book.stars.remove(other)
            versions.append(client.get(art, secure=True).content)
            self.assertEqual(client.get(family.get_absolute_url(), secure=True).status_code, 200)

        def local(route):
            addr = route.request.url
            if addr in routes:
                mime, body = routes[addr]
                return route.fulfill(content_type=mime, body=body)
            if addr.startswith(site + "/static/"):
                return route.fulfill(
                    response=route.fetch(url=self.live_server_url + urlsplit(addr).path)
                )
            route.abort()

        with sync_playwright() as pw:
            for engine in (pw.chromium, pw.webkit):
                routes[site + art] = ("application/json", versions[0])
                browser = engine.launch()
                try:
                    p = browser.new_page(
                        viewport={"width": 360, "height": 780},
                        is_mobile=True,
                        has_touch=True,
                        locale="zh-CN",
                    )
                    p.route("**/*", local)
                    for mode in ("card", "thanks"):
                        url = site + page.get_absolute_url() + mode + "/?lang=en"
                        p.goto(url)
                        info = json.loads(p.locator("#poster-info").text_content())
                        self.assertEqual(info["quote"], quote)
                        expected = site + family.get_absolute_url() if mode == "thanks" else url
                        if mode == "card":
                            self.assertEqual(info["role"], "Teacher")
                            self.assertEqual(info["highlights"], ["抖开", "包起", "捏紧"])
                        self.assertEqual(
                            info["prefix"], "My student says: " if mode == "thanks" else ""
                        )
                        p.evaluate("""() => {
                          window.typeSizes=[];
                          const proto=CanvasRenderingContext2D.prototype;
                          const fill=proto.fillText;
                          proto.fillText=function(value,...args){
                            if (!this.sizes) window.typeSizes.push(this.sizes={});
                            this.sizes[value]=Number(this.font.match(/([0-9]+)px/)[1]);
                            return fill.call(this,value,...args);
                          };
                        }""")
                        p.tap("#save")
                        expect(p.locator("#poster")).to_be_visible(timeout=8000)
                        key = info["prefix"] if mode == "thanks" else info["title"]
                        sizes = next(rows for rows in p.evaluate("window.typeSizes") if key in rows)
                        lines = [line for line in sizes if line and line in quote]
                        self.assertEqual("".join(lines), quote)
                        self.assertEqual(len({sizes[line] for line in lines}), 1)
                        quote_size = sizes[lines[0]]
                        if mode == "thanks":
                            self.assertEqual(max(sizes.values()), quote_size)
                            self.assertEqual(quote_size, sizes[info["prefix"]])
                            self.assertNotIn("TEST", sizes)
                            self.assertNotIn("抖开", sizes)
                            self.assertEqual(info["awards"], [])
                        else:
                            self.assertEqual(max(sizes.values()), sizes[info["title"]])
                            self.assertGreater(sizes[info["title"]], quote_size)
                            self.assertGreater(quote_size, sizes["抖开"])
                            self.assertEqual(len({sizes[line] for line in info["highlights"]}), 1)
                        other_url = (
                            site + family.get_absolute_url() if mode == "card"
                            else site + page.get_absolute_url() + "card/?lang=en"
                        )
                        with poster_image(p, "#poster-next") as other_image:
                            self.assertEqual(other_image.width, 1080)
                            self.assertEqual(
                                [tag.text for tag in zxingcpp.read_barcodes(other_image)], [other_url]
                            )
                        with poster_image(p) as image:
                            self.assertEqual(image.width, 1080)
                            tags = zxingcpp.read_barcodes(image)
                            self.assertEqual([tag.text for tag in tags], [expected])
                            rgb = image.convert("RGB")
                            corner = tags[0].position.top_left
                            paper = rgb.getpixel((10, rgb.height - 10))
                            self.assertEqual(rgb.getpixel((corner.x - 12, corner.y - 12)), paper)
                            self.assertEqual(rgb.getpixel((corner.x, corner.y - 25)), paper)
                            compressed = io.BytesIO()
                            rgb.resize((540, image.height // 2), Image.Resampling.LANCZOS).save(
                                compressed, "JPEG", quality=75
                            )
                            with Image.open(compressed) as shared:
                                self.assertEqual(
                                    [tag.text for tag in zxingcpp.read_barcodes(shared)], [expected]
                                )
                        self.assertTrue(
                            p.evaluate("document.documentElement.scrollWidth<=innerWidth")
                        )
                        if mode == "thanks":
                            initial = p.locator("#poster").evaluate("im=>im.naturalHeight")
                            for version in [1, 2, 3, 0]:
                                p.tap("#share-close")
                                routes[site + art] = ("application/json", versions[version])
                                p.evaluate("window.typeSizes=[]")
                                p.tap("#save")
                                expect(p.locator("#save")).to_be_enabled(timeout=8000)
                                expect(p.locator("#poster")).to_be_visible()
                                lines = next(
                                    rows for rows in p.evaluate("window.typeSizes") if key in rows
                                )
                                height = p.locator("#poster").evaluate(
                                    "async im=>{await im.decode();return im.naturalHeight}"
                                )
                                self.assertEqual("family" in lines, version in (1, 2))
                                self.assertEqual("time" in lines, version in (2, 3))
                                self.assertEqual("France" in lines, version in (2, 3))
                                if version:
                                    self.assertGreater(height, initial)
                                else:
                                    self.assertEqual(height, initial)
                finally:
                    browser.close()


class MobilePractice(StaticLiveServerTestCase):
    def test_gemini_coach_return_on_webkit(self):
        from pathlib import Path
        from unittest.mock import patch

        from django.contrib.auth.models import User

        from . import intake
        from .models import Family

        cache.clear()
        home = Family.objects.create(manager=User.objects.create_user("cook"), name="虚构测试家庭")
        book = Book.objects.create(pk=17, family=home, public=True)
        doc = dict(
            title="小碗饭",
            pride="TEST",
            region="浙江",
            cook="测试",
            language="zh",
            country="CN",
            ingredients=[dict(name="熟米饭", amount="", unit="")],
            steps=["把熟米饭盛入小碗。"],
        )
        first = Page.objects.create(book=book, approved=True, number=1, doc=doc)
        reader = Family.objects.create(manager=User.objects.create_user("reader"), name="测试")
        self.client.force_login(reader.manager)
        text = (Path(__file__).parent / "fixtures/gemini-coach-zh.txt").read_text()
        data = json.loads(text)
        with sync_playwright() as tool, tool.webkit.launch() as browser:
            p = browser.new_page(
                locale="zh-CN",
                is_mobile=True,
                has_touch=True,
                viewport={"width": 320, "height": 740},
            )
            p.set_default_timeout(5000)
            p.context.add_cookies(
                [
                    dict(
                        name="sessionid",
                        value=self.client.cookies["sessionid"].value,
                        url=self.live_server_url,
                    )
                ]
            )
            url = self.live_server_url + first.get_absolute_url()
            self.assertEqual(p.goto(url).status, 200, p.locator("body").inner_text()[:180])
            p.evaluate("Object.defineProperty(navigator,'clipboard',{value:undefined})")
            p.tap("#coach")
            expect(p.locator("#coach-prompt")).to_be_visible()
            expect(p.locator("#coach-return")).to_contain_text("导入复现记录")
            p.tap("#coach-return")
            raw = p.locator("#write textarea[name=raw]")
            expect(raw).to_be_focused()
            raw.fill("UNSELECTED")
            p.set_input_files(
                ".practice-import [name=document]",
                dict(name="cooking.txt", mimeType="text/plain", buffer=text.encode()),
            )
            p.tap("[value=practice]")
            expect(p.locator("#import-note")).to_contain_text("二选一", timeout=1200)
            p.select_option("#import-source", "file")
            p.context.set_offline(True)
            p.tap("[value=practice]")
            expect(p.locator("#import-note")).to_contain_text("联网")
            expect(raw).to_have_value("UNSELECTED")
            p.context.set_offline(False)
            with patch.object(intake, "read_input", wraps=intake.read_input) as received:
                p.tap("[value=practice]")
                expect(p.locator("#id_result")).to_have_value(data["result"])
            received.assert_called_once()
            self.assertNotIn("raw", received.call_args.args[0].POST)
            expect(p.locator("#id_kind")).to_have_value("")
            expect(p.locator("#write [value=note]")).to_be_visible()
            p.select_option("#id_kind", "success")
            p.tap("[value=note]")
            p.wait_for_url(url + "#letter-*")
        note = Note.objects.get()
        self.assertEqual(note.page, first)
        self.assertEqual(note.family, reader)
        self.assertEqual(note.changes, data["changes"])
        self.assertEqual(note.practice["effect"], data["effect"])
        self.assertFalse(note.practice.get("items"))
        first.refresh_from_db()
        self.assertEqual(first.doc, doc)

    def test_gemini_spanish_reply_after_signup(self):
        from pathlib import Path

        from django.contrib.auth.models import User

        from .models import Family

        cache.clear()
        home = Family.objects.create(manager=User.objects.create_user("cook"), name="TEST")
        book = Book.objects.create(pk=17, family=home, public=True)
        doc = dict(
            title="拌黄瓜",
            cook="外婆",
            language="zh",
            country="CN",
            region="浙江",
            pride="TEST",
            steps=[],
            ingredients=[
                dict(name="黄瓜", amount="", unit=""),
                dict(name="盐", amount="", unit="", original="两根手指捏一撮"),
            ],
        )
        first = Page.objects.create(book=book, approved=True, number=1, doc=doc)
        latest = Page.objects.create(
            book=book,
            approved=True,
            number=2,
            doc={**doc, "ingredients": list(reversed(doc["ingredients"]))},
        )
        text = (Path(__file__).parent / "fixtures/gemini-practice-es.txt").read_text()
        with sync_playwright() as tool, tool.chromium.launch() as browser:
            p = browser.new_page(
                locale="es", is_mobile=True, has_touch=True, viewport={"width": 320, "height": 780}
            )
            p.set_default_timeout(5000)
            p.context.grant_permissions(["clipboard-read", "clipboard-write"])
            url = self.live_server_url + first.get_absolute_url()
            p.goto(url)
            p.tap("#coach")
            expect(p.locator("#coach")).to_contain_text("Copiad")
            coach = p.evaluate("navigator.clipboard.readText()")
            destination = url + "?write=practice#write"
            self.assertIn(destination, coach)
            self.assertIn("Español (es)", coach)
            expect(p.locator("#coach-return")).to_contain_text("Importar")
            p.tap("#coach-return")
            expect(p).to_have_url(destination)
            expect(p.locator("#write")).to_contain_text("Importar")
            p.tap("#write a[href^='/login/']")
            p.tap("main a[href^='/signup/']")
            secret = secrets.token_urlsafe(24)
            for name, value in dict(
                username="reader@example.com",
                family="TEST familia",
                password1=secret,
                password2=secret,
            ).items():
                p.fill("#id_" + name, value)
            p.select_option("#id_country", "ES")
            fill_signup_code(p)
            p.check("#id_authority")
            p.tap("form:has(#id_family) button:not([type=button])")
            expect(p).to_have_url(destination)
            raw = p.locator(".practice-import textarea[name=raw]")
            expect(raw).to_be_in_viewport()
            expect(p.locator("#write [value=note]")).to_have_count(0)
            expect(p.locator("#write [value=practice]")).to_be_visible()
            raw.fill(text)
            p.tap("[value=practice]")
            expect(p.locator("#id_result")).to_have_value("Me quedó crujiente.")
            expect(p.locator("#id_diff-0-confirm")).to_have_count(0)
            p.goto(url + "?write=1#write")
            p.tap(".practice-import > summary")
            p.tap('[data-copy-prompt="practice-prompt"]')
            expect(p.locator('[data-copy-prompt="practice-prompt"]')).to_contain_text("Copiad")
            self.assertIn("Español (es)", p.evaluate("navigator.clipboard.readText()"))
            p.goto(self.live_server_url + latest.get_absolute_url() + "?write=1#write")
            p.tap(".practice-import > summary")
            p.fill(".practice-import textarea[name=raw]", text)
            p.tap("[value=practice]")
            expect(p.locator("#practice-return")).to_contain_text("Ver con la versión original")
            p.tap("#coach")
            p.tap("#coach-return")
            expect(p.locator(".practice-import textarea[name=raw]:visible")).to_be_focused()
            expect(p.locator("#practice-origin textarea")).to_have_value(text.strip())
            self.assertTrue(p.evaluate("document.documentElement.scrollWidth<=innerWidth"))
            p.tap("#practice-return")
            # A preview is a POST response. Reloading its action URL would lose
            # the imported changes even before the reader edits the form.
            p.select_option(".locale", "fr")
            expect(p.locator("#language-status")).to_contain_text("français")
            expect(p.locator("#id_result")).to_have_value("Me quedó crujiente.")
            expect(p.locator("#id_diff-0-confirm")).to_have_count(0)
            expect(p.locator("#id_diff-0-action")).to_have_value("swap")
            expect(p.locator(".adjustment summary").first).to_contain_text("黄瓜")
            p.select_option("#id_kind", "attempt")
            expect(p.locator("#write .optional-place")).to_contain_text("¡Me salió!")
            expect(p.locator("#write")).to_contain_text("No incluyas direcciones")
            p.tap("[value=note]")
            expect(p.locator(".practice-diff").first).to_contain_text("calabacín")
            self.assertTrue(p.url.startswith(url + "#letter-"))
            expect(p.locator("html")).to_have_attribute("lang", "fr")
        note = Note.objects.get()
        self.assertEqual(note.page, first)
        self.assertEqual(note.practice["items"], json.loads(text)["items"])
        self.assertFalse(note.share_origin)
        first.refresh_from_db()
        self.assertEqual(first.doc, doc)

    def test_import_or_manual_on_original_revision(self):
        from django.contrib.auth.models import User

        from .models import Family

        cache.clear()
        home = Family.objects.create(manager=User.objects.create_user("home"), name="测试家庭")
        book = Book.objects.create(family=home, public=True)
        page = Page.objects.create(
            book=book,
            number=1,
            approved=True,
            doc=dict(
                title="食材对照测试",
                cook="测试家人",
                pride="测试用亲笔宣言",
                country="CN",
                region="浙江",
                language="zh",
                ingredients=[
                    dict(name="原料甲", amount="100", unit="g"),
                    dict(
                        name="原料乙",
                        amount="100",
                        unit="g",
                        original="家里的一把",
                        basis="measured",
                    ),
                    dict(name="原料丙", amount="100", unit="g"),
                    dict(name="原料丁", amount="100", unit="g"),
                ],
                steps=["测试步骤"],
                yield_text="2人",
                conditions="测试",
                cues="测试",
                unknown="未知",
            ),
        )
        latest = Page.objects.create(
            book=book,
            number=2,
            approved=True,
            doc={
                **page.doc,
                "title": "新版",
                "ingredients": list(reversed(page.doc["ingredients"])),
            },
        )
        guest = Family.objects.create(manager=User.objects.create_user("other"), name="试做家庭")
        self.client.force_login(guest.manager)
        with sync_playwright() as pw:
            for engine, width in [(pw.webkit, 320), (pw.chromium, 390)]:
                browser = engine.launch()
                try:
                    p = browser.new_page(
                        is_mobile=True, locale="zh-CN", viewport=dict(width=width, height=800)
                    )
                    p.set_default_timeout(5000)
                    p.context.add_cookies(
                        [
                            dict(
                                name="sessionid",
                                value=self.client.cookies["sessionid"].value,
                                url=self.live_server_url,
                            )
                        ]
                    )
                    p.goto(self.live_server_url + page.get_absolute_url() + "?write=1#write")
                    expect(p.locator("#id_result")).to_be_visible()
                    expect(p.locator("#id_source")).not_to_be_visible()
                    if width == 320:
                        p.fill("#id_result", "未发送")
                        expect(p.locator("#coach-return")).to_be_hidden()
                        p.click("#coach")
                        p.click("#coach-return")
                        expect(p.locator(".practice-import [name=raw]")).to_be_in_viewport()
                        expect(p.locator("#id_result")).to_have_value("未发送")
                        self.assertIn("mama/recreation/1", p.input_value("#practice-prompt"))
                        payload = dict(
                            format="mama/recreation/1",
                            recipe=book.pk,
                            version=1,
                            result="模拟试做反馈",
                            source="测试超市 1\n2 号货架",
                            effect="第一份\n第二份",
                            actual_yield="4 personas",
                            items=[
                                dict(action="swap", ref=1, name="替代原料", reason="原料缺货\n换了品牌"),
                                dict(action="amount", ref=2, amount="¼", unit="kilogramo"),
                                dict(action="remove", ref=3),
                                dict(action="amount", ref=4, amount="0.01", unit="克"),
                            ],
                        )
                        # A shared home link now opens a revision with the ingredients reversed.
                        p.goto(
                            self.live_server_url
                            + latest.get_absolute_url()
                            + "?write=practice#write"
                        )
                        expect(p.locator(".practice-import textarea[name=raw]")).to_be_in_viewport()
                        p.set_input_files(
                            ".practice-import input[name=document]",
                            dict(
                                name="attempt.txt",
                                mimeType="text/plain",
                                buffer=json.dumps(payload).encode(),
                            ),
                        )
                        p.click("button[value=practice]")
                        expect(p.locator("#practice-return")).to_contain_text("v1")
                        expect(p.locator("#repair-text")).to_have_count(0)
                        p.click("#practice-return")
                        expect(p.locator("#dish")).to_contain_text("食材对照测试")
                        expect(p.locator(".adjustment summary").first).to_contain_text("原料甲")
                        expect(p.locator("#id_result")).to_have_value("模拟试做反馈")
                        expect(p.locator("#id_kind")).to_have_value("")
                        expect(p.locator("#id_comparable")).not_to_be_checked()
                        self.assertEqual(p.input_value("#id_source"), payload["source"])
                        self.assertEqual(p.input_value("#id_diff-0-reason"), payload["items"][0]["reason"])
                        expect(p.locator("#id_effect")).to_be_visible()
                        p.fill("#id_effect", "A\nB")
                        p.fill("#id_problems", "C\nD")
                        expect(p.locator("#id_effect")).to_have_value("A\nB")
                        expect(p.locator("#id_problems")).to_have_value("C\nD")
                        expect(p.locator("#id_diff-0-confirm")).to_have_count(0)
                        p.check("#id_comparable")
                    else:
                        p.fill("#id_result", "直接填写")
                        p.click(".practice > summary")
                        p.fill("#id_source", "本地 1\n2 号货架")
                        p.click("#diff-editor > summary")
                        p.select_option("#id_diff-0-action", "add")
                        p.fill("#id_diff-0-name", "A\nB")
                        p.fill("#id_diff-0-reason", "C\nD")
                        p.click(".adjustment [data-clear]")
                        expect(p.locator("#id_diff-0-name")).to_have_value("")
                        expect(p.locator("#id_diff-0-reason")).to_have_value("")
                        p.select_option("#id_diff-0-action", "remove")
                        expect(p.locator("#id_diff-0-name")).to_be_disabled()
                        p.select_option("#id_diff-0-ref", "1")
                        p.select_option("#id_diff-0-ref", "2")
                        expect(p.locator("#id_diff-0-confirm")).to_have_count(0)
                    p.click("#diff-add")
                    i = 4 if width == 320 else 1
                    p.select_option(f"#id_diff-{i}-action", "add")
                    p.fill(f"#id_diff-{i}-name", "新增原料")
                    p.select_option("#id_kind", "attempt")
                    expect(p.locator("#note-permission")).to_have_count(0)
                    photo = dict(
                        name="test.jpg", mimeType="image/jpeg", buffer=sample_image().read()
                    )
                    p.set_input_files("#id_image", photo)
                    p.click(".clear-selection")
                    expect(p.locator("#note-permission")).to_have_count(0)
                    expect(p.locator(f"#id_diff-{i}-name")).to_have_value("新增原料")
                    p.set_input_files("#id_image", photo)
                    expect(p.locator("#id_permission")).to_have_count(0)
                    self.assertTrue(p.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                    p.click("button[value=note]")
                    feedback = "模拟试做反馈" if width == 320 else "直接填写"
                    letter = p.locator("[id^=letter-]").filter(has_text=feedback).first
                    expect(letter).to_be_visible()
                    anchor = p.url
                    p.goto(self.live_server_url + latest.get_absolute_url())
                    expect(p.locator(".practice-diff")).to_have_count(0)
                    crosslink = p.locator("#practice-versions a")
                    expect(crosslink).to_have_text("v1 (1)" if width == 320 else "v1 (2)")
                    self.assertTrue(p.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                    crosslink.click()
                    expect(p).to_have_url(anchor)
                    expect(letter).to_be_in_viewport()
                    letter.locator(".permalink").click()
                    expect(p.locator("article img").first).to_be_visible()
                    expect(p.locator(".practice-diff")).to_contain_text("新增原料")
                    lines = p.locator("article [data-letter-line]").all_text_contents()
                    self.assertIn(payload["source"] if width == 320 else "本地 1\n2 号货架", lines)
                    if width == 320:
                        expect(p.locator(".practice-diff")).to_contain_text("替代原料")
                        expect(p.locator(".practice-diff")).to_contain_text("25%")
                        expect(p.locator(".practice-diff")).to_contain_text("¼ kilogramo")
                        expect(p.locator(".practice-diff")).to_contain_text("家里的一把")
                        url = self.live_server_url + page.get_absolute_url() + "export/"
                        exported = p.request.get(url).json()
                        self.assertEqual(exported["recipe"]["ingredients"], page.doc["ingredients"])
                        record = exported["responses"][0]["practice"]
                        self.assertEqual(record["actual_yield"], "4 personas")
                        self.assertEqual(record["source"], payload["source"])
                        self.assertEqual(record["items"][0]["reason"], payload["items"][0]["reason"])
                        self.assertEqual((record["effect"], record["problems"]), ("A\nB", "C\nD"))
                        self.assertEqual(record["items"][1]["unit"], "kilogramo")
                        expect(p.locator(".practice-diff")).to_contain_text(">99.9%")
                        expect(p.locator(".practice-diff")).not_to_contain_text("100%")
                    self.assertTrue(p.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                finally:
                    browser.close()
        self.assertEqual(page.notes.count(), 2)
        self.assertFalse(book.latest.notes.exists())


class MobilePride(StaticLiveServerTestCase):
    def test_own_words_only(self):
        from django.contrib.auth.models import User

        from .models import Family

        user = User.objects.create_user("pride-author")
        Family.objects.create(manager=user, name="家庭测试")
        self.client.force_login(user)
        with sync_playwright() as pw:
            for engine in [pw.webkit, pw.chromium]:
                browser = engine.launch()
                try:
                    for locale, words, ending in [
                        ("zh-CN", "我家的第一", "我家的第一！"),
                        ("ja-JP", "うちが一番", "うちが一番！"),
                        ("en-US", "My favorite", "My favorite!"),
                        ("ko-KR", "최고", "최고!"),
                        ("de-DE", "Die besten", "Die besten!"),
                        ("it-IT", "Il migliore", "Il migliore!"),
                        ("pt-BR", "O melhor", "O melhor!"),
                        ("es-ES", "Mi favorita", "¡Mi favorita!"),
                        ("fr-FR", "Ma préférée", "Ma préférée !"),
                    ]:
                        p = browser.new_page(
                            is_mobile=True,
                            has_touch=True,
                            locale=locale,
                            viewport={"width": 320 if engine == pw.webkit else 390, "height": 780},
                        )
                        p.context.add_cookies(
                            [
                                dict(
                                    name="sessionid",
                                    value=self.client.cookies["sessionid"].value,
                                    url=self.live_server_url,
                                )
                            ]
                        )
                        p.set_default_timeout(4000)
                        p.goto(self.live_server_url + "/record/?manual=1")
                        line = p.locator("#id_pride")
                        mark = p.locator("#pride-mark")
                        expect(line).to_have_value("")
                        expect(mark).to_be_visible()
                        self.assertEqual(
                            line.evaluate("el=>new FormData(el.form).getAll('pride')"), [""]
                        )
                        self.assertTrue(
                            p.evaluate("document.documentElement.scrollWidth<=innerWidth")
                        )
                        if locale == "zh-CN":
                            expect(line).to_have_attribute(
                                "placeholder", "我妈包的饺子是全世界得肉率最高的饺子！"
                            )
                        for value in [words + "？", words + "!!!", words + "。", words + "！"]:
                            line.fill(value)
                            expect(mark).not_to_be_visible()
                            expect(line).to_have_value(value)
                        line.dispatch_event("compositionstart")
                        line.fill(words)
                        line.dispatch_event("compositionend")
                        expect(line).to_have_value(words)
                        self.assertEqual(
                            line.evaluate("el=>new FormData(el.form).get('pride')"), words
                        )
                        mark.tap()
                        expect(line).to_have_value(ending)
                        line.press("Backspace")
                        expect(line).to_have_value(ending[:-1])
                        expect(mark).not_to_be_visible()
                        p.reload()
                        mark.tap()
                        expect(mark).not_to_be_visible()
                        expect(line).to_have_value("")
                        p.reload()
                        line.press("Backspace")
                        expect(mark).not_to_be_visible()
                        expect(line).to_have_value("")
                        p.close()
                finally:
                    browser.close()


class MobilePosterLanguage(StaticLiveServerTestCase):
    def test_poster_switch_keeps_unsent_recreation(self):
        from django.contrib.auth.models import User

        from . import covers, translations
        from .models import CoverTranslation, CoverUsage, Family, Tribute
        from .test_discovery import BASE

        cache.clear()
        home = Family.objects.create(name="TEST", manager=User.objects.create_user("cook"))
        doc = dict(BASE, title="TEST dish", highlights=["TEST step"], steps=["TEST step"])
        page = home.books.create(public=True).pages.create(
            number=1,
            approved=True,
            doc=doc,
            translations={"fr": ["TEST FR " + line for line in translations.lines(doc)]},
        )
        Tribute.objects.create(page=page, enabled=True, relation="daughter")
        CoverTranslation.objects.create(
            fingerprint=covers.identity(page, "es"),
            page=page,
            target="es",
            ready=dict(title="TEST ES", pride="TEST ES quote"),
        )
        reader = User.objects.create_user("reader")
        Family.objects.create(name="Reader", manager=reader)
        self.client.force_login(reader)
        url = self.live_server_url + page.get_absolute_url()
        with sync_playwright() as pw:
            for engine in (pw.chromium, pw.webkit):
                with self.subTest(browser=engine.name), engine.launch() as browser:
                    p = browser.new_page(
                        is_mobile=True,
                        has_touch=True,
                        locale="en",
                        viewport=dict(width=320, height=780),
                    )
                    p.set_default_timeout(4000)
                    p.context.add_cookies(
                        [
                            dict(
                                name="sessionid",
                                value=self.client.cookies["sessionid"].value,
                                url=self.live_server_url,
                            )
                        ]
                    )
                    p.goto(url + "?write=1#write")
                    p.fill("#id_result", "TEST draft")
                    p.select_option("#poster-lang", "fr")
                    expect(p.locator(".poster-picks")).to_contain_text("TEST FR TEST step")
                    expect(p.locator("#id_result")).to_have_value("TEST draft")
                    expect(p.locator("#postcard .family-side")).to_have_count(0)
                    # A pending FileReader callback must not restore a stale image.
                    p.evaluate("""() => {
                        const read = FileReader.prototype.readAsDataURL;
                        FileReader.prototype.readAsDataURL = function(blob) {
                            FileReader.prototype.readAsDataURL = read;
                            window.finishPoster = () => read.call(this, blob);
                            document.body.dataset.readingPoster = "yes";
                        };
                        window.pausePoster = hidden => {
                            Object.defineProperty(document,'hidden',{value:hidden,configurable:true});
                            document.dispatchEvent(new Event('visibilitychange'));
                        };
                    }""")
                    p.tap("#save")
                    expect(p.locator("body")).to_have_attribute("data-reading-poster", "yes", timeout=8000)
                    p.evaluate("pausePoster(true)")
                    p.evaluate("pausePoster(false)")
                    expect(p.locator("#save")).to_be_enabled(timeout=3000)
                    expect(p.locator("#share-view")).to_be_hidden()
                    p.evaluate("finishPoster()")
                    expect(p.locator("#poster[src], #poster-next[src]")).to_have_count(0)
                    expect(p.locator("#id_result")).to_have_value("TEST draft")
                    p.tap("#save")
                    expect(p.locator("#poster")).to_be_visible(timeout=8000)
                    track = p.locator(".share-track")
                    self.assertTrue(track.evaluate("el=>el.scrollWidth>el.clientWidth"))
                    track.evaluate("el=>el.scrollLeft=el.scrollWidth")
                    expect(p.locator("#poster-next")).to_be_in_viewport()
                    expect(p.locator("#actions")).to_have_attribute(
                        "data-public", page.get_absolute_url() + "thanks/?lang=fr"
                    )
                    # Returning offline must not leave an unchecked PNG available.
                    p.evaluate("pausePoster(true)")
                    expect(p.locator("#output")).to_be_hidden()
                    p.context.set_offline(True)
                    p.evaluate("pausePoster(false)")
                    expect(p.locator("#message")).to_contain_text("refresh")
                    expect(p.locator("#output")).to_be_hidden()
                    expect(p.locator("#poster[src], #poster-next[src]")).to_have_count(0)
                    expect(p.locator("#id_result")).to_have_value("TEST draft")
                    p.context.set_offline(False)
                    p.tap("#share-close")
                    p.tap("#save")
                    expect(p.locator("#poster")).to_be_visible(timeout=8000)
                    expect(p.locator("#send")).to_be_enabled()
                    p.tap("#share-close")
                    p.select_option("#poster-lang", "es")
                    expect(p.locator(".poster-picks div")).to_have_text("TEST step")
                    expect(p.locator("#poster")).not_to_be_visible()
                    expect(p.locator("#poster[src], #poster-next[src]")).to_have_count(0)
                    expect(p.locator("#poster-auto")).to_be_visible()
                    expect(p.locator("#poster-title")).to_have_text("TEST ES")
                    expect(p.locator("#poster-source")).not_to_be_visible()
                    expect(p.locator("#postcard .card-quote")).to_have_text(doc["pride"])
                    p.evaluate("""Object.defineProperties(navigator,{
                        clipboard:{value:{writeText:text=>new Promise(resolve=>{
                            window.copiedURL=text; window.finishLink=resolve;
                        })}},
                        share:{value:undefined}
                    })""")
                    p.tap("#save")
                    expect(p.locator("#poster")).to_be_visible(timeout=8000)
                    p.tap("#send")
                    self.assertEqual(p.evaluate("copiedURL"), url + "card/?lang=es")
                    expect(p.locator("#message input")).to_have_value(url + "card/?lang=es")
                    p.evaluate("finishLink()")
                    expect(p.locator("#message input")).to_have_value(url + "card/?lang=es")
                    p.tap("#send")
                    expect(p.locator("#message input")).to_have_value(url + "card/?lang=es")
                    p.tap("#share-close")
                    p.route("**/card/**", lambda route: route.abort(), times=1)
                    p.select_option("#poster-lang", "fr")
                    expect(p.locator("#poster-lang")).to_have_value("es")
                    expect(p.locator("#language-message")).to_contain_text("Try again")
                    p.select_option("#poster-lang", "ja")
                    expect(p.locator("#poster-source")).to_be_visible()
                    p.evaluate("finishLink()")
                    expect(p.locator("#message")).to_be_empty()
                    self.assertGreaterEqual(p.locator("#poster-lang").bounding_box()["height"], 44)
                    self.assertTrue(p.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                    expect(p.locator("#poster-title")).to_have_text(doc["title"])
                    p.select_option("#poster-lang", "original")
                    expect(p.locator("#poster-source")).not_to_be_visible()
                    expect(p.locator(".poster-picks div")).to_have_text("TEST step")
                    expect(p.locator("#poster-auto")).not_to_be_visible()
                    expect(p.locator("#id_result")).to_have_value("TEST draft")
                    expect(p).to_have_url(url + "?write=1#write")
        self.assertFalse(Note.objects.exists())
        self.assertFalse(CoverUsage.objects.exists())
        self.assertEqual(CoverTranslation.objects.count(), 1)


class MobileLike(StaticLiveServerTestCase):
    def test_reaction_preserves_letter_and_respects_cooldown(self):
        from django.contrib.auth.models import User

        from .models import Family
        from .test_discovery import BASE

        cache.clear()
        home = Family.objects.create(
            name="TEST", manager=User.objects.create_user("cook"), home_country="CN"
        )
        recipe = home.books.create(public=True).pages.create(
            number=1,
            approved=True,
            doc={**BASE, "relation": "爸爸", "country": "CN", "region": "浙江"},
        )
        url = self.live_server_url + recipe.get_absolute_url()
        for name, reduce in [("chromium", False), ("webkit", True)]:
            user = User.objects.create_user(name)
            Family.objects.create(name="TEST", manager=user, home_country="FR" if reduce else "CN")
            self.client.force_login(user)
            with sync_playwright() as pw:
                b = getattr(pw, name).launch()
                try:
                    p = b.new_page(
                        viewport={"width": 320, "height": 720},
                        is_mobile=True,
                        has_touch=True,
                        locale="zh-CN",
                        reduced_motion="reduce" if reduce else "no-preference",
                    )
                    p.context.add_cookies(
                        [
                            dict(
                                name="sessionid",
                                value=self.client.cookies["sessionid"].value,
                                url=self.live_server_url,
                            )
                        ]
                    )
                    p.set_default_timeout(5500)
                    p.goto(url + "?write=1#write")
                    if name == "chromium":
                        p.context.grant_permissions(["clipboard-write", "clipboard-read"])
                        p.tap("#coach")
                        expect(p.locator("#coach")).to_contain_text("已复制")
                        copied = p.evaluate("navigator.clipboard.readText()")
                        self.assertEqual(copied, p.locator("#coach-prompt").input_value())
                        self.assertIn(url + "?write=practice#write", copied)
                    else:
                        p.evaluate("Object.defineProperty(navigator,'clipboard',{value:undefined})")
                        p.tap("#coach")
                        expect(p.locator("#coach-prompt")).to_be_visible()
                        self.assertTrue(
                            p.locator("#coach-prompt").evaluate(
                                "el=>el.selectionEnd===el.value.length && !el.selectionStart"
                            )
                        )
                    p.fill("#id_result", "未发送的复现记录")
                    toast = p.locator("#star-thanks")
                    star = p.locator("#star button")
                    p.route("**/action/", lambda r: r.fulfill(status=429), times=1)
                    star.tap()
                    expect(p.locator(".share-result")).to_contain_text("未能确认")
                    expect(star).to_have_attribute("aria-pressed", "false")
                    expect(toast).not_to_have_class("arrived")
                    if reduce:
                        star.tap()
                        expect(toast).to_contain_text("8,000公里")
                        expect(toast.locator("i")).to_have_css("animation-name", "none")
                    else:
                        star.tap()
                        expect(toast).to_contain_text("多吃一碗饭")
                    expect(toast).to_have_css("pointer-events", "none")
                    expect(toast).to_have_class("arrived")
                    expect(p.locator("#id_result")).to_have_value("未发送的复现记录")
                    if reduce:
                        expect(toast).not_to_have_class("arrived", timeout=4600)
                    star.tap()
                    expect(star).to_have_attribute("aria-pressed", "false")
                    expect(toast).not_to_have_class("arrived")
                    star.tap()
                    expect(star).to_have_attribute("aria-pressed", "true")
                    expect(toast).not_to_have_class("arrived")
                    self.assertEqual(p.url, url + "?write=1#write")
                finally:
                    b.close()


class StoryLanguages(StaticLiveServerTestCase):
    def test_family_updates_story_without_sharing_private_recipe(self):
        from django.contrib.auth.models import User

        from .models import Family

        cache.clear()
        owner = User.objects.create_user("TEST_OWNER")
        family = Family.objects.create(manager=owner, name="TEST_FAMILY")
        book = family.books.create(public=True)
        book.pages.create(number=1, approved=True, doc=dict(language="zh", title="公开的菜谱"))
        book.pages.create(
            number=2, doc=dict(language="zh", title="PRIVATE_RECIPE", country="CN", region="浙江")
        )
        self.client.force_login(owner)
        for name in ("chromium", "webkit"):
            item = book.memories.create(kind="story", text="测试记录 3", public=True)
            url = self.live_server_url + item.get_absolute_url()
            with sync_playwright() as tools:
                browser = getattr(tools, name).launch()
                try:
                    opts = dict(
                        is_mobile=True, has_touch=True, viewport={"width": 320, "height": 760}
                    )
                    a = browser.new_page(locale="zh-CN", **opts)
                    a.context.add_cookies(
                        [
                            dict(
                                name="sessionid",
                                value=self.client.cookies["sessionid"].value,
                                url=self.live_server_url,
                            )
                        ]
                    )
                    v = browser.new_page(locale="es-MX", **opts)
                    requests = []
                    v.on(
                        "request",
                        lambda r: (
                            requests.append(r.url)
                            if r.method != "GET" or "/cards/translation" in r.url
                            else None
                        ),
                    )
                    for p in (a, v):
                        p.set_default_timeout(5000)
                        p.add_init_script(
                            "Object.defineProperty(navigator,'clipboard',{value:undefined})"
                        )
                    a.goto(url)
                    a.click('a[href$="languages/"]')
                    a.check(".target-picker [value=es]")
                    a.tap("#copy-prompt")
                    expect(a.locator("#notes")).to_be_visible()
                    prompt = a.input_value("#notes")
                    self.assertIn("family memory into en, es", prompt)
                    self.assertNotIn("PRIVATE_RECIPE", prompt)
                    self.assertNotIn("浙江", prompt)
                    self.assertEqual(json.loads(prompt.splitlines()[-1]), [item.text])
                    a.fill("#raw", json.dumps(dict(en=["TEST 3"], es=["Prueba 3"])))
                    expect(a.locator("#review")).to_contain_text("Prueba 3")
                    a.click("form:has(#raw) button")
                    expect(a).to_have_url(url)
                    v.goto(url)
                    expect(v.locator('a[href$="languages/"]')).to_have_count(0)
                    expect(v.locator(".story-languages")).to_have_count(0)
                    expect(v.locator(".memory")).to_have_text("Prueba 3")
                    self.assertTrue(v.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                    v.tap("[data-copy-prompt=story-request]")
                    expect(v.locator("#story-request")).to_be_visible()
                    text = v.input_value("#story-request")
                    self.assertIn(item.text, text)
                    self.assertNotIn("Prueba 3", text)
                    self.assertNotIn("PRIVATE_RECIPE", v.content())
                    v.tap(".memory-reading-toggle")
                    expect(v.locator(".memory")).to_have_text(item.text)
                    v.tap(".memory-reading-toggle")
                    expect(v.locator(".memory")).to_have_text("Prueba 3")
                    a.goto(url + "languages/")
                    a.click("button[name=remove][value=es]")
                    expect(a).to_have_url(url)
                    v.goto(url + "?read=es")
                    expect(v.locator(".memory")).to_have_text(item.text)
                    self.assertNotIn("Prueba 3", v.content())
                    self.assertEqual(requests, [])
                finally:
                    browser.close()


class AlignmentFlow(StaticLiveServerTestCase):
    def test_album_labels_clear_controls_and_photo(self):
        from django.contrib.auth.models import User

        from .media import fallback
        from .models import Family

        home = Family.objects.create(manager=User.objects.create_user("test"), name="TEST ALBUM")
        for name in ("123", "小梅 & Ana"):
            book = Book.objects.create(family=home, public=True)
            photo = fallback(home, sample_image().read(), None)
            book.memories.create(kind="photo", public=True, portrait=photo)
            page = book.pages.create(
                number=1,
                approved=True,
                portrait=photo,
                warm=False,
                doc=dict(
                    title="TEST",
                    pride="TEST",
                    language="zh",
                    cook=name,
                    country="US",
                    region="US-CA",
                    steps=[],
                    ingredients=[],
                ),
            )
        with sync_playwright() as tool:
            for engine, lang in ((tool.webkit, "zh-CN"), (tool.chromium, "de")):
                with engine.launch() as browser:
                    p = browser.new_page(
                        locale=lang,
                        is_mobile=True,
                        has_touch=True,
                        viewport={"width": 320, "height": 760},
                    )
                    p.goto(self.live_server_url + page.get_absolute_url())
                    p.tap("#dish a")
                    expect(p.locator(".cooks [aria-current]")).to_have_text("小梅 & Ana")
                    p.locator(".moment img").evaluate("img=>img.decode()")
                    p.evaluate("document.fonts.ready")
                    mascot = p.locator(".album-head .map").bounding_box()
                    first = p.locator(".cooks a").first.bounding_box()
                    self.assertLessEqual(mascot["y"] + mascot["height"], first["y"])
                    label = p.locator(".where").bounding_box()
                    photo = p.locator(".moment img").bounding_box()
                    self.assertLessEqual(label["y"] + label["height"], photo["y"] + 13)
                    self.assertTrue(p.evaluate("document.documentElement.scrollWidth<=innerWidth"))

    def test_recorder_and_visitor(self):
        import re
        from unittest.mock import patch

        cache.clear()
        base = self.live_server_url
        errors = []
        samples = [
            ("饺子", "妈妈", "good"),
            ("博士面", "爸爸", "good"),
            ("烤鸡", "", "good"),
            ("长寿面", "爸爸", "evil"),
            ("剩菜炒饭", "爸爸", "neutral"),
        ]
        with (
            sync_playwright() as pw,
            patch("kitchen.alignments.season", return_value="dad") as event,
        ):
            browser = pw.chromium.launch()
            a = household(browser, base, errors, "author", "zh-CN", 375)
            b = household(browser, base, errors, "supporter", "zh-CN", 320)
            urls = []
            for i, (title, role, side) in enumerate(samples):
                a.goto(base + "/record/")
                # Fixtures exercise presentation only, not cooking instructions.
                doc = dict(
                    title=title,
                    language="zh",
                    cook=role or "叔叔",
                    country="CN",
                    region="浙江",
                    **({"relation": role} if role else {}),
                    conditions="历史故事，仅供记录" if side == "evil" else "TEST",
                )
                a.click("#bring")
                a.fill("#raw", json.dumps(dict(format="mama/1", recipe=doc)))
                a.click("button[name=import]")
                expect(a.locator("#align-good")).to_be_checked()
                expect(a.locator(".alignment-picker")).to_be_hidden()
                expect(a.locator("label[for=id_image]")).to_contain_text("大厨和菜品的合照")
                if not a.locator(".publish-later[open]").count():
                    a.click(".publish-later > summary")
                if i == 0 or side != "good":
                    a.get_by_text("菜谱阵营 · 可选", exact=True).click()
                if i == 0:
                    for key, why, note in [
                        (
                            "evil",
                            "我希望全世界都知道我吃过什么。",
                            "这是一份值得存证的家庭食谱。",
                        ),
                        (
                            "neutral",
                            "虽然不知道他/她在干什么，但他/她看起来很有把握。",
                            "这是一份值得研究的家庭食谱。",
                        ),
                        (
                            "good",
                            "我希望全世界都能吃到这个。",
                            "这是一份值得传承的家庭食谱。",
                        ),
                    ]:
                        a.click(f"label[for=align-{key}]")
                        shown = a.locator(".alignment-picker > div > div:visible")
                        expect(shown).to_have_count(1)
                        expect(shown).to_have_text(why + note)
                if side != "good":
                    a.click(f"label[for=align-{side}]")
                open_pride(a)
                a.fill("#id_pride", "测试用手写宣言")
                a.click('.edit-pages a[href="#notes"]')
                add_test_english(a)
                a.click(PUBLISH_RECIPE)
                if i == 0:
                    a.click(".party-close")
                expect(a.locator("[value=withdraw]")).to_be_visible()
                urls.append(a.url)
                expect(a.locator(".classification")).to_have_class(re.compile(".*side-" + side))
            album = a.locator(".trail a").first.get_attribute("href")
            b.goto(base + album)
            expect(b.locator(".alignment-stats b")).to_have_text(["3", "1", "1"])
            expect(b.locator(".alignment-stats small")).to_have_text(["60%", "20%", "20%"])
            b.goto(urls[3])
            b.locator("#dish a").click()
            expect(b.locator(".cooks [aria-current]")).to_have_text("爸爸")
            expect(b.locator(".snapshot")).to_have_count(3)
            expect(b.locator(".alignment-stats b")).to_have_text(["1", "1", "1"])
            expect(b.locator(".alignment-stats small")).to_have_text(["34%", "33%", "33%"])
            b.locator(".cooks").get_by_text("妈妈", exact=True).click()
            expect(b.locator(".snapshot")).to_have_count(1)
            expect(b.locator(".alignment-stats b")).to_have_text(["1", "0", "0"])
            self.assertTrue(b.evaluate("document.documentElement.scrollWidth<=innerWidth"))
            b.locator(".cooks").get_by_text("全部", exact=True).click()
            expect(b.locator(".snapshot")).to_have_count(5)
            expect(b.locator(".alignment-stats b")).to_have_text(["3", "1", "1"])
            b.goto(base + "/")
            b.get_by_text("邪恶爸爸菜谱", exact=True).click()
            expect(b.locator(".snapshot")).to_have_count(1)
            b.locator(".snapshot .moment").click()
            expect(b).to_have_url(urls[3])
            expect(b.locator("[value=classify]")).to_have_count(0)
            b.get_by_text("我赞同这个判定", exact=True).click()
            expect(b.locator("#classification small")).to_have_text("1 人赞同")
            expect(b.locator("button[value=star]")).to_be_visible()
            b.click("[value=unagree]")
            expect(b.locator("#classification small")).to_have_text("0 人赞同")
            a.goto(urls[3])
            a.click(".classification summary")
            a.click("label[for=align-neutral]")
            a.click("[value=classify]")
            expect(a.locator(".classification summary")).to_contain_text("中立")
            b.goto(base + album)
            expect(b.locator(".alignment-stats b")).to_have_text(["3", "0", "2"])
            event.return_value = "mom"
            b.goto(base + "/search/")
            b.get_by_text("善良妈妈菜谱", exact=True).click()
            b.locator(".snapshot .moment").click()
            expect(b).to_have_url(urls[0])
            expect(b.locator("[value=agree]")).to_be_visible()
            event.return_value = ""
            b.reload()
            expect(b.locator("[value=agree]")).to_have_count(0)
            self.assertFalse(errors)
            browser.close()


class IngredientFlow(StaticLiveServerTestCase):
    def test_private_and_feed(self):
        cache.clear()
        base = self.live_server_url
        errors = []
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            a = household(browser, base, errors, "author", "zh-CN", 375)
            b = household(browser, base, errors, "reader", "zh-CN", 320)

            def draft(title, food):
                a.goto(base + "/record/")
                doc = dict(
                    title=title,
                    language="zh",
                    cook="TEST",
                    country="CN",
                    region="浙江",
                    ingredients=[food],
                    steps=["测试步骤"],
                    relation="妈妈",
                    conditions="TEST",
                )
                a.click("#bring")
                a.fill("#raw", json.dumps(dict(format="mama/1", recipe=doc)))
                a.click("button[name=import]")
                if food == "人体组织":
                    expect(a.get_by_text("不支持将人体组织作为食材", exact=False)).to_be_visible()
                    return
                open_pride(a)
                a.fill("#id_pride", "测试用手写宣言")
                a.click('.edit-pages a[href="#notes"]')
                a.click(PRIVATE_SAVE)
                expect(a.locator("#dish")).to_contain_text(title)

            draft("TEST", "人体组织")
            draft("TEST", "狗肉")
            expect(a.locator("#release")).to_have_count(0)
            expect(a.get_by_text("Mama’s Recipe 不支持公开发布", exact=False)).to_be_visible()
            b.goto(a.url)
            expect(b.locator("#dish")).to_have_count(0)
            draft("狗狗生日蛋糕", "牛肉")
            expect(a.locator("#release input[type=checkbox]")).to_have_count(0)
            expect(a.locator("#ingredient-hint")).to_have_count(0)
            for term in ("猫肉", "狗肉", "人体组织"):
                expect(a.locator("#release")).not_to_contain_text(term)
            a.click("#release")
            sample_cover(a)
            a.click('.edit-pages a[href="#notes"]')
            add_test_english(a)
            a.click(PUBLISH_RECIPE)
            a.click(".party-close")
            expect(a.locator("[value=withdraw]")).to_be_visible()
            url = a.url
            for value, count in [("beef", 0), ("香菜", 1), ("牛肉", 0), ("", 1)]:
                b.goto(base + "/mine/settings/")
                b.fill("#preferences input[name=ingredients]", value)
                b.click("#preferences button")
                expect(b).to_have_url(base + "/")
                expect(b.locator(".snapshot")).to_have_count(count)
                b.goto(url)
                expect(b.locator("#dish")).to_contain_text("狗狗生日蛋糕")
            draft("TEST", "地羊")
            expect(a.locator("#ingredient-hint")).to_be_visible()
            expect(a.locator("#release input[type=checkbox]")).to_have_count(0)
            expect(a.locator("[name=consent]")).to_have_count(0)
            a.click("#release")
            sample_cover(a)
            a.click('.edit-pages a[href="#notes"]')
            add_test_english(a)
            a.click(PUBLISH_RECIPE)
            expect(a.locator("[value=withdraw]")).to_be_visible()
            self.assertFalse(errors)
            browser.close()


class SafetyJourney(StaticLiveServerTestCase):
    def test_hold_appeal_and_publish(self):
        from unittest.mock import patch

        from django.contrib.auth.models import User

        from .test_safety import DENY, WAIT, simulated

        cache.clear()
        errors = []
        base = self.live_server_url
        self.client.force_login(
            User.objects.create(username="reviewer", is_superuser=True, is_staff=True)
        )
        with sync_playwright() as pw, patch("kitchen.safety.evaluate", side_effect=simulated):
            browser = pw.chromium.launch()
            a = household(browser, base, errors, "author", "zh-CN", 375)
            reviewer = browser.new_page(locale="zh-CN", viewport={"width": 375, "height": 850})
            reviewer.context.add_cookies(
                [{"name": k, "value": v.value, "url": base} for k, v in self.client.cookies.items()]
            )
            visitor = browser.new_page(locale="zh-CN")
            doc = dict(
                title="TEST",
                language="zh",
                country="CN",
                region="浙江",
                cook="TEST",
                relation="妈妈",
                steps=["测试步骤"],
                ingredients=["面粉"],
            )
            a.click("#bring")
            a.fill("#raw", json.dumps(dict(recipe={**doc, "steps": [DENY]})))
            a.click("button[name=import]")
            expect(a.get_by_text("这段内容未通过社区安全检查", exact=False)).to_be_visible()
            expect(a.locator("#save")).to_have_count(0)
            a.fill("#raw", json.dumps(dict(recipe=doc)))
            a.click("button[name=import]")
            open_pride(a)
            a.fill("#id_pride", WAIT)
            a.click('.edit-pages a[href="#notes"]')
            a.click(PRIVATE_SAVE)
            expect(a.locator("#release")).to_be_visible()
            a.click("#release")
            sample_cover(a)
            a.click('.edit-pages a[href="#notes"]')
            add_test_english(a)
            a.click(PUBLISH_RECIPE)
            expect(a.get_by_text("这条还没公开", exact=False)).to_be_visible()
            url = a.url
            self.assertEqual(visitor.goto(url).status, 404)
            a.goto(base + "/community/")
            a.fill("textarea[name=text]", "TEST context")
            a.click("[value=appeal]")
            reviewer.goto(base + "/community/")
            expect(reviewer.get_by_text("TEST context")).to_be_visible()
            reviewer.fill("textarea[name=text]", "TEST checked")
            reviewer.click("[value=clear]")
            self.assertEqual(visitor.goto(url).status, 404)
            a.goto(url)
            a.click("#release")
            expect(a.locator("[name=use_private_cover]")).to_have_count(0)
            a.click('.edit-pages a[href="#notes"]')
            add_test_english(a)
            a.click(PUBLISH_RECIPE)
            a.click(".party-close")
            expect(a.locator("[value=withdraw]")).to_be_visible()
            self.assertEqual(visitor.goto(a.url).status, 200)
            self.assertFalse(errors)
            browser.close()


class ShareLanguages(StaticLiveServerTestCase):
    def test_family_card_canvas_and_copy_fallback(self):
        from django.contrib.auth.models import User

        from .models import Family
        from .test_discovery import BASE

        cache.clear()
        owner, visitor = [
            Family.objects.create(manager=User.objects.create(username=name), name=name)
            for name in ("测试相册", "TEST")
        ]
        book = owner.books.create(public=True)
        page = book.pages.create(number=1, approved=True, doc={**BASE, "pride": "TEST!"})
        book.stars.add(visitor)
        Note.objects.create(
            page=page,
            family=visitor,
            kind="success",
            country="FR",
            share_origin=True,
            result="TEST",
        )
        link = self.live_server_url + owner.get_absolute_url() + "honors/"
        with sync_playwright() as tool:
            for engine, lang, button, phrases, hold in [
                (
                    tool.chromium,
                    "ja",
                    "家族カードを作る",
                    ("星1個", "再現成功1回", "1の国・地域"),
                    "長押しでコピー",
                ),
                (
                    tool.webkit,
                    "fr",
                    "Créer une carte de famille",
                    ("1 étoile", "1 recette reproduite avec succès", "1 pays ou territoire"),
                    "Appui long pour copier",
                ),
            ]:
                with engine.launch() as browser:
                    p = browser.new_page(
                        locale=lang, viewport={"width": 360, "height": 780}, is_mobile=True
                    )
                    p.set_default_timeout(5000)
                    p.add_init_script("""
                    Object.defineProperty(navigator,'share',{configurable:true,value:undefined});
                    Object.defineProperty(navigator,'clipboard',{value:undefined});
                    window.drawn=[];
                    const ctx=CanvasRenderingContext2D.prototype, draw=ctx.fillText;
                    ctx.fillText=function(text,...args){window.drawn.push(text);return draw.call(this,text,...args)};
                    """)
                    p.goto(link)
                    p.get_by_role("button", name=button).click()
                    image = p.locator(".card-output img")
                    expect(image).to_be_visible()
                    self.assertEqual(image.evaluate("img => img.naturalWidth"), 1080)
                    lines = p.evaluate("drawn")
                    for phrase in (*phrases, owner.name):
                        self.assertTrue(any(phrase in line for line in lines), lines)
                    stats = [line for line in lines if any(phrase in line for phrase in phrases)]
                    self.assertEqual(
                        [
                            part.strip()
                            for line in stats
                            for part in line.removeprefix("★ ").split(" · ")
                        ],
                        list(phrases),
                    )
                    p.click(".postcard .share")
                    expect(p.locator(".card-status")).to_contain_text(hold)
                    expect(p.locator(".card-status input")).to_have_value(link)
                    p.evaluate("""Object.defineProperty(navigator, 'share', {configurable:true,
                        value:async()=>{throw new DOMException("Cancel","AbortError")}})""")
                    p.click(".postcard .share")
                    expect(p.locator(".card-status")).to_be_empty()
                    p.evaluate("""Object.defineProperty(navigator, 'share', {
                        value:()=>new Promise(()=>{})})""")
                    p.click(".postcard .share")
                    expect(p.locator(".card-status input")).to_have_value(link)
                    expect(p.locator(".card-status input")).to_have_attribute("aria-label", hold)
                    self.assertTrue(p.evaluate("document.documentElement.scrollWidth<=innerWidth"))


class MobileProvenance(StaticLiveServerTestCase):
    def test_localized_province_from_suggestions_to_poster(self):
        from django.contrib.auth.models import User

        from .models import Family
        from .test_discovery import BASE

        family = Family.objects.create(
            manager=User.objects.create(username="province"), name="TEST"
        )
        for region in ("浙江", "山西", "陕西"):
            family.books.create(public=True).pages.create(
                number=1, approved=True, doc={**BASE, "country": "CN", "region": region}
            )
        with sync_playwright() as pw:
            for engine, language, region, location in [
                (pw.chromium, "ja", "浙江省", "中国 · 浙江省"),
                (pw.webkit, "ko", "산시(陝西)성", "중국 · 산시(陝西)성"),
                (pw.webkit, "it", "Shanxi", "Cina · Shanxi"),
            ]:
                with engine.launch() as browser:
                    p = browser.new_page(
                        locale=language, viewport={"width": 360, "height": 800}, is_mobile=True
                    )
                    p.set_default_timeout(5000)
                    for path in ("/signup/", "/search/"):
                        p.goto(self.live_server_url + path)
                        country = p.locator("[name=country]")
                        if path == "/search/":
                            p.click(".refine summary")
                            country.fill("CN")
                            country.blur()
                        else:
                            country.select_option("CN")
                        options = p.locator("datalist[id^=regions-] option")
                        expect(options).to_have_count(34)
                        self.assertIn(region, options.evaluate_all("xs => xs.map(x=>x.value)"))
                    p.fill("[name=region]", region)
                    p.click(".refine button")
                    expect(p.locator(".snapshot")).to_have_count(1)
                    expect(p.locator(".where")).to_contain_text(location)
                    p.click(".snapshot .moment")
                    expect(p.locator(".story-meta")).to_contain_text(location)
                    p.goto(p.url + "card/")
                    info = json.loads(p.locator("#poster-info").text_content())
                    self.assertEqual(info["location"], location)
                    p.click("#save")
                    expect(p.locator("#poster")).to_be_visible()
                    self.assertTrue(p.evaluate("document.documentElement.scrollWidth<=innerWidth"))


@override_settings(LEGACY_GUEST_PREVIEW=True)
class MobileInterviewLanguage(StaticLiveServerTestCase):
    def test_new_chat_same_chat_and_correction(self):
        from pathlib import Path

        from .locales import READING

        cache.clear()
        sample = (Path(__file__).parent / "fixtures/chatgpt-split-draft.txt").read_text()
        with sync_playwright() as tool:
            for engine, code in [(tool.chromium, "es"), (tool.webkit, "ja"), (tool.chromium, "fr")]:
                with engine.launch() as browser:
                    p = browser.new_page(
                        locale=code,
                        is_mobile=True,
                        has_touch=True,
                        viewport={"width": 360, "height": 800},
                    )
                    p.set_default_timeout(4500)
                    clipboard = engine.name == "chromium"
                    if clipboard:
                        p.context.grant_permissions(["clipboard-read", "clipboard-write"])
                    else:
                        p.add_init_script(
                            "Object.defineProperty(navigator,'clipboard',{value:undefined})"
                        )
                    p.goto(self.live_server_url + "/start/")
                    self.assertTrue(
                        p.locator(".login-link").evaluate("el=>el.scrollWidth<=el.clientWidth")
                    )
                    for kind in ("interview", "export", "repair"):
                        if kind == "repair":
                            p.click("#bring")
                            p.fill("#raw", "TEST_PRIVATE_INPUT")
                            p.tap("[name=import]")
                        btn = p.locator(f'[data-copy-prompt="{kind}-text"]')
                        field = p.locator(f"#{kind}-text")
                        expected = field.input_value()
                        self.assertNotIn("TEST_PRIVATE_INPUT", expected)
                        if kind == "interview":
                            self.assertIn(READING["Organize recipe"][code], expected)
                        else:
                            self.assertIn("$schema", expected)
                        btn.tap()
                        if clipboard:
                            message = (
                                "Copied · paste into a new chat"
                                if kind == "interview"
                                else "Copied · paste in the same chat"
                            )
                            expect(btn).to_have_text(READING[message][code])
                            self.assertEqual(p.evaluate("navigator.clipboard.readText()"), expected)
                        else:
                            expect(field).to_be_visible()
                            self.assertEqual(
                                field.evaluate(
                                    "el => el.value.substring(el.selectionStart, el.selectionEnd)"
                                ),
                                expected,
                            )
                            expect(btn).to_have_text(READING["Selected · copy now"][code])
                            field.dispatch_event("copy")
                        self.assertTrue(
                            p.evaluate("document.documentElement.scrollWidth<=innerWidth")
                        )
                    p.fill("#raw", sample)
                    p.tap("[name=import]")
                    expect(p.locator("h1")).to_have_text("回家小碗")
                    expect(p.locator("#keep")).to_contain_text(
                        READING[
                            "Sign in or start an album within 30 minutes. You can add photos and praise before saving privately."
                        ][code]
                    )
                    expect(p.locator("#id_pride")).to_have_count(0)
                    self.assertTrue(p.evaluate("document.documentElement.scrollWidth<=innerWidth"))
        self.assertFalse(Page.objects.exists())


@override_settings(LEGACY_GUEST_PREVIEW=True)
class MobileGuestPublication(StaticLiveServerTestCase):
    def test_complete_missing_roots_before_first_save(self):
        from pathlib import Path

        sample = (Path(__file__).parent / "fixtures/gemini-ja-zh.txt").read_text()
        with sync_playwright() as tool:
            for engine, locale in [(tool.webkit, "zh-CN"), (tool.chromium, "en")]:
                cache.clear()
                with self.subTest(locale=locale), engine.launch() as browser:
                    p = browser.new_page(
                        locale=locale,
                        is_mobile=True,
                        has_touch=True,
                        viewport={"width": 320, "height": 800},
                    )
                    p.set_default_timeout(5000)
                    p.goto(self.live_server_url + "/start/")
                    p.click("#bring")
                    p.fill("#raw", sample)
                    p.tap("button[name=import]")
                    p.click('.edit-pages a[href="#recipe"]')
                    p.fill("[data-doc=title]", "修改后的菜名")
                    p.click('.edit-pages a[href="#recipe"]')
                    p.tap("details:has(button[value=signup]) summary")
                    password = secrets.token_urlsafe(24)
                    for key, value in dict(
                        family="TEST",
                        username=f"home-{engine.name}@example.com",
                        password1=password,
                        password2=password,
                    ).items():
                        p.fill("#id_" + key, value)
                    p.select_option("#id_country", "US")
                    fill_signup_code(p)
                    p.check("#id_authority")
                    p.tap("button[value=signup]")
                    p.click('.edit-pages a[href="#recipe"]')
                    expect(p.locator("[data-doc=title]")).to_have_value("修改后的菜名")
                    p.click('.edit-pages a[href="#family"]')
                    p.fill("#id_relation", "外婆")
                    expect(p.locator("#id_country")).to_be_visible()
                    expect(p.locator("#id_country")).to_have_value("")
                    p.select_option("#id_country", "CN")
                    expect(p.locator("#recipe-editor datalist option")).to_have_count(34)
                    p.fill("#id_region", "浙江")
                    open_pride(p)
                    p.fill("#id_pride", "TEST!")
                    self.assertTrue(p.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                    p.click('.edit-pages a[href="#notes"]')
                    p.tap(PRIVATE_SAVE)
                    expect(p.locator("#release")).to_be_visible()
                    expect(p.locator("#release [name=consent]")).to_have_count(0)
                    self.assertEqual(browser.new_page().request.get(p.url).status, 404)
                    p.tap("#release")
                    sample_cover(p)
                    p.locator("[data-key=step]").first.fill("拍碎黄瓜，再拌匀。")
                    p.click('.edit-pages a[href="#notes"]')
                    add_test_english(p)
                    p.tap(PUBLISH_RECIPE)
                    p.tap(".party-close")
                    expect(p.locator("[value=withdraw]")).to_be_visible()
                    guest = browser.new_page(locale="zh-CN")
                    guest.goto(p.url)
                    expect(guest.locator("#story")).to_contain_text("浙江")
                    expect(guest.locator("#recipe")).to_contain_text("两根手指捏一撮")
        self.assertEqual(Page.objects.filter(approved=True).count(), 2)
        for page in Page.objects.filter(approved=True).select_related("book__family"):
            self.assertEqual(page.book.family.home_country, "US")
            self.assertEqual(page.doc["country"], "CN")
            self.assertTrue(page.approved)

    def test_missing_credit_in_a_different_language(self):
        from pathlib import Path

        # Simulate an early export by omitting the identity from an actual reply.
        data = json.loads((Path(__file__).parent / "fixtures/gemini-ja-zh.txt").read_text())
        known = {key: data["recipe"].pop(key) for key in ("title", "cook", "language")}
        data["recipe"].update(country="CN", region="浙江")
        with sync_playwright() as tool:
            for engine, locale in ((tool.webkit, "ja"), (tool.chromium, "es")):
                cache.clear()
                with self.subTest(locale=locale), engine.launch() as browser:
                    p = browser.new_page(
                        locale=locale,
                        is_mobile=True,
                        has_touch=True,
                        viewport={"width": 320, "height": 780},
                    )
                    p.set_default_timeout(5000)
                    p.goto(self.live_server_url + "/start/")
                    p.click("#bring")
                    p.fill("#raw", json.dumps(data, ensure_ascii=False))
                    p.tap("button[name=import]")
                    p.click('.edit-pages a[href="#recipe"]')
                    p.tap("details:has(button[value=signup]) summary")
                    password = secrets.token_urlsafe(24)
                    for key, value in dict(
                        family="TEST",
                        username=f"recorder-{locale}@example.com",
                        password1=password,
                        password2=password,
                    ).items():
                        p.fill("#id_" + key, value)
                    p.select_option("#id_country", "US")
                    fill_signup_code(p)
                    p.check("#id_authority")
                    p.tap("button[value=signup]")
                    p.click('.edit-pages a[href="#recipe"]')
                    expect(p.locator("#id_missing_title")).to_have_value("")
                    p.fill("#id_missing_title", known["title"])
                    p.click('.edit-pages a[href="#family"]')
                    expect(p.locator("#id_country")).to_have_value("CN")
                    expect(p.locator("#id_missing_cook")).to_have_value("")
                    expect(p.locator("#id_missing_language")).to_have_value("")
                    p.fill("#id_relation", "外婆")
                    p.fill("#id_missing_cook", known["cook"])
                    p.select_option("#id_missing_language", label="中文")
                    self.assertTrue(p.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                    open_pride(p)
                    p.fill("#id_pride", "TEST!")
                    p.click('.edit-pages a[href="#notes"]')
                    p.tap(PRIVATE_SAVE)
                    expect(p.locator("#release")).to_be_visible()
                    guest = browser.new_page(locale="zh-CN")
                    self.assertEqual(guest.request.get(p.url).status, 404)
                    p.tap("#release")
                    sample_cover(p)
                    p.locator("[data-key=step]").first.fill("拍碎黄瓜，再拌匀。")
                    p.click('.edit-pages a[href="#notes"]')
                    add_test_english(p)
                    p.tap(PUBLISH_RECIPE)
                    p.tap(".party-close")
                    expect(p.locator("[value=withdraw]")).to_be_visible()
                    guest.goto(p.url)
                    for value in (known["title"], known["cook"], "两根手指捏一撮", "TEST!"):
                        expect(guest.locator("main")).to_contain_text(value)
        self.assertEqual(Page.objects.filter(approved=True).count(), 2)
        for page in Page.objects.all():
            self.assertEqual({key: page.doc[key] for key in known}, known)

    def test_continue_private_draft_and_publish(self):
        from pathlib import Path

        from .locales import LANGUAGES, READING

        sample = (Path(__file__).parent / "fixtures/gemini-ja-zh.txt").read_text()
        with sync_playwright() as tool:
            for code, _ in LANGUAGES[2:]:
                cache.clear()
                engine = tool.webkit if code in ("ja", "pt", "it") else tool.chromium
                save = READING["Save privately"][code]
                publish = READING["Publish recipe"][code]
                with self.subTest(code=code), engine.launch() as browser:
                    p = browser.new_page(
                        locale=code,
                        is_mobile=True,
                        has_touch=True,
                        viewport={"width": 320, "height": 800},
                    )
                    p.set_default_timeout(5000)
                    p.goto(self.live_server_url + "/start/")
                    p.click("#bring")
                    p.fill("#raw", sample)
                    p.tap("button[name=import]")
                    p.click('.edit-pages a[href="#recipe"]')
                    p.tap("details:has(button[value=signup]) summary")
                    password = secrets.token_urlsafe(24)
                    for key, value in dict(
                        family="TEST",
                        username=f"draft-{code}@example.com",
                        password1=password,
                        password2=password,
                    ).items():
                        p.fill("#id_" + key, value)
                    p.select_option("#id_country", "CN")
                    fill_signup_code(p)
                    p.check("#id_authority")
                    p.tap("button[value=signup]")
                    expect(p.locator(PRIVATE_SAVE)).to_have_text(save)
                    expect(p.locator(PUBLISH_RECIPE)).to_have_text(READING["Publish recipe"][code])
                    expect(p.locator('label[for="id_relation"]')).to_contain_text(
                        READING["Relationship to me"][code]
                    )
                    open_pride(p)
                    expect(p.locator("#id_pride")).to_have_value("")
                    self.assertTrue(p.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                    p.click('.edit-pages a[href="#notes"]')
                    p.tap(PRIVATE_SAVE)
                    expect(p.locator("#dish")).to_contain_text("拌黄瓜")
                    expect(p.locator("#release")).to_have_text(publish)
                    p.click('a[href$="/edit/?interview=1"]')
                    expect(p.locator(".follow-up summary").first).to_have_text(
                        READING["Check the included notes"][code]
                    )
                    expect(p.locator(".follow-up")).to_contain_text(
                        READING["Organize recipe"][code]
                    )
                    self.assertTrue(p.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                    prompt = p.locator("#follow-text").input_value()
                    self.assertIn("两根手指捏一撮", prompt)
                    self.assertIn(f"({code})", prompt)
                    updated = json.loads(sample)
                    updated["recipe"].update(country="CN", region="浙江", relation="外婆", steps=["拍碎，拌匀。"])
                    p.click("#bring")
                    p.fill("#raw", json.dumps(updated))
                    p.tap("button[name=import]")
                    expect(p.locator(".revision")).not_to_contain_text("What changed")
                    p.click('.edit-pages a[href="#recipe"]')
                    p.set_input_files(
                        "#id_image",
                        dict(
                            name="family.jpg", mimeType="image/jpeg", buffer=sample_image().read()
                        ),
                    )
                    expect(p.locator(".upload-preview")).to_be_visible()
                    expect(p.locator("#id_permission")).to_have_count(0)
                    p.click('.edit-pages a[href="#notes"]')
                    p.tap(PRIVATE_SAVE)
                    expect(p.locator("#release")).to_have_text(publish)
                    p.tap("#release")
                    expect(p.locator("[name=consent]")).to_have_count(0)
                    expect(p.locator("#id_pride")).to_be_focused()
                    self.assertTrue(p.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                    p.fill("#id_pride", "TEST 原话！")
                    p.click('.edit-pages a[href="#notes"]')
                    expect(p.locator("[name=use_private_cover]")).to_have_count(0)
                    add_test_english(p)
                    p.tap(PUBLISH_RECIPE)
                    p.tap(".party-close")
                    expect(p.locator("[value=withdraw]")).to_be_visible()
                    guest = browser.new_page(locale=code)
                    guest.goto(p.url)
                    expect(guest.locator("#story")).to_contain_text("TEST 原话！")
                    expect(guest.locator("#recipe")).to_contain_text("两根手指捏一撮")
                    expect(guest.locator(".full-photo")).to_be_visible()
                    self.assertEqual(guest.request.get(p.url + "picture/?shared=1").status, 200)
        self.assertEqual(Book.objects.filter(public=True).count(), len(LANGUAGES[2:]))
        self.assertEqual(Page.objects.filter(number=1, approved=False).count(), len(LANGUAGES[2:]))


class MobileDraftLanguage(StaticLiveServerTestCase):
    @override_settings(LEGACY_GUEST_PREVIEW=True)
    def test_preserve_interview_on_language_change(self):
        from pathlib import Path
        from urllib.parse import parse_qs

        cache.clear()
        raw = (Path(__file__).parent / "fixtures/gemini-ja-zh.txt").read_text()
        with sync_playwright() as tool:
            for engine in (tool.chromium, tool.webkit):
                with self.subTest(engine=engine.name), engine.launch() as browser:
                    p = browser.new_page(
                        is_mobile=True,
                        has_touch=True,
                        locale="en",
                        viewport={"width": 320, "height": 780},
                    )
                    p.set_default_timeout(3500)
                    posts = []
                    p.on("request", lambda req: posts.append(req) if req.method == "POST" else None)
                    p.goto(self.live_server_url + "/start/")
                    p.select_option(".locale", "ja")
                    expect(p.locator("html")).to_have_attribute("lang", "ja")
                    posts.clear()
                    p.click("#bring")
                    if engine.name == "chromium":
                        p.route("**/static/album.js*", lambda route: route.abort(), times=1)
                        p.reload()
                        p.fill("#raw", raw)
                        p.add_script_tag(url="/static/album.js?late")
                    else:
                        p.set_input_files(
                            "[name=document]",
                            dict(name="sample.txt", mimeType="text/plain", buffer=raw.encode()),
                        )
                    p.select_option(".locale", "fr")
                    expect(p.locator("#language-status")).to_contain_text("français", timeout=2500)
                    self.assertEqual(len(posts), 1)
                    self.assertTrue(posts[0].url.endswith("/language/"))
                    self.assertEqual(
                        set(parse_qs(posts[0].post_data)), {"language", "csrfmiddlewaretoken"}
                    )
                    self.assertTrue(p.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                    self.assertEqual(
                        p.evaluate(
                            "Object.keys(localStorage).length+Object.keys(sessionStorage).length"
                        ),
                        0,
                    )
                    expect(p.locator("html")).to_have_attribute("lang", "ja")
                    if engine.name == "chromium":
                        expect(p.locator("#raw")).to_have_value(raw)
                    else:
                        self.assertEqual(
                            p.locator("[name=document]").evaluate("el=>el.files[0].name"),
                            "sample.txt",
                        )
                    p.tap("button[name=import]")
                    expect(p.locator("html")).to_have_attribute("lang", "fr")
                    expect(p.locator("h1")).to_have_text("拌黄瓜")
                    expect(p.locator("#recipe")).to_contain_text("两根手指捏一撮")
        self.assertFalse(Page.objects.exists())

    def test_edit_survives_failed_switch_and_another_tab(self):
        from .models import Portrait

        cache.clear()
        with sync_playwright() as tool:
            for engine in (tool.chromium, tool.webkit):
                with self.subTest(engine=engine.name), engine.launch() as browser:
                    errors = []
                    p = household(
                        browser, self.live_server_url, errors, "cook-" + engine.name, "zh-CN", 360
                    )
                    p.goto(self.live_server_url + "/record/?manual=1")
                    expect(p.locator(".locale")).to_be_visible()
                    text = "我的原话，逗号也留着！"
                    p.fill("#id_pride", text)
                    p.set_input_files(
                        "#id_image",
                        dict(name="test.jpg", mimeType="image/jpeg", buffer=sample_image().read()),
                    )
                    expect(p.locator(".upload-preview")).to_be_visible()
                    # Simulate returning from a chat tab with the original page still alive.
                    with p.expect_popup() as popup:
                        p.evaluate("window.open('/about/', '_blank'); void 0")
                    other = popup.value
                    other.wait_for_load_state()
                    other.bring_to_front()
                    p.bring_to_front()
                    other.close()
                    posts = []
                    p.on(
                        "request",
                        lambda req: posts.append(req.url) if req.method == "POST" else None,
                    )
                    p.route("**/language/", lambda route: route.abort(), times=1)
                    p.select_option(".locale", "es")
                    expect(p.locator("#language-status")).to_contain_text("没能切换")
                    expect(p.locator(".locale")).to_have_value("zh-hans")
                    p.select_option(".locale", "es")
                    expect(p.locator("#language-status")).to_contain_text("español")
                    expect(p.locator("#id_pride")).to_have_value(text)
                    expect(p.locator("#id_permission")).to_have_count(0)
                    expect(p.locator(".upload-preview")).to_be_visible()
                    self.assertEqual(
                        p.locator("#id_image").evaluate("el=>el.files[0].name"), "test.jpg"
                    )
                    self.assertEqual(posts, [self.live_server_url + "/language/"] * 2)
                    self.assertEqual(errors, [])
        self.assertFalse(Portrait.objects.exists())
        self.assertFalse(Page.objects.exists())


class MobileRecipeEditor(StaticLiveServerTestCase):
    def test_edit_and_share_only_the_selected_step(self):
        from pathlib import Path

        from .models import Memory

        errors = []
        for engine_name in ("chromium", "webkit"):
            cache.clear()
            with sync_playwright() as pw, getattr(pw, engine_name).launch() as browser:
                a = household(browser, self.live_server_url, errors, engine_name, "zh-CN", 320)
                a.set_default_timeout(4500)
                expect(a.locator("#export-copy")).to_be_visible()
                expect(a.locator("#raw")).to_have_count(0)
                a.evaluate(
                    "Object.defineProperty(navigator,'clipboard',{value:{writeText:async()=>{}}})"
                )
                a.click("#interview-copy")
                expect(a.locator("#export-copy")).to_be_visible()
                a.click("#export-copy")
                expect(a.locator("#bring.ready")).to_contain_text("导入菜谱")
                a.click("#bring")
                expect(a.locator("#interview-copy")).to_have_count(0)
                raw = json.loads(
                    (Path(__file__).parent / "fixtures/chatgpt-measures.txt").read_text()
                )
                raw["recipe"]["memories"] = [{"kind": "first", "text": "PRIVATE"}]
                a.fill("#raw", json.dumps(raw, ensure_ascii=False))
                a.click("button[name=import]")
                editor = a.locator("#recipe-editor")
                expect(editor).to_be_visible()
                a.fill("[data-doc=cook]", "测试家人")
                a.fill("#id_relation", "阿姨")
                a.click('.edit-pages a[href="#notes"]')
                a.fill("[data-doc=conditions]", "TEST TOOLS")
                open_pride(a)
                a.fill("[data-key=text]", "PRIVATE STORY")
                a.fill("#id_pride", "TEST!")
                a.click('.edit-pages a[href="#recipe"]')
                a.fill("[data-doc=title]", "测试菜")
                ingredient = a.locator("#ingredient-rows .edit-row").nth(1)
                expect(ingredient.locator("[data-key=amount]")).to_have_value("18")
                ingredient.locator("[data-key=amount]").fill("19")
                ingredient.locator("[data-key=original]").fill("测试一把")
                a.click("#new-step")
                a.locator("[data-key=step]").last.fill("TEST LAST")
                a.locator("[data-key=step]").nth(1).fill("TEST FIRST")
                for i in (1, 2):
                    a.locator("[data-step-file]").nth(i).set_input_files(
                        {
                            "name": "photo.jpg",
                            "mimeType": "image/jpeg",
                            "buffer": sample_image().read(),
                        }
                    )
                a.click("#step-rows .erase >> nth=0")
                expect(a.locator(".step-picker img:visible")).to_have_count(2)
                expect(a.locator("#id_permission")).to_have_count(0)
                self.assertTrue(a.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                a.click('.edit-pages a[href="#notes"]')
                a.click(PRIVATE_SAVE)
                expect(a.locator("#release")).to_be_visible()
                expect(a.locator(".step-shot")).to_have_count(2)
                expect(a.locator("#step-1")).to_contain_text("TEST FIRST")
                expect(a.locator("#step-2")).to_contain_text("TEST LAST")
                expect(a.locator("#recipe")).to_contain_text("19 g")
                expect(a.locator("#recipe")).to_contain_text("测试一把")
                private = a.locator("#step-2 .step-shot").get_attribute("href")
                url = a.url
                a.click("#release")
                sample_cover(a)
                expect(a.locator("#step-rows [data-prior-share]:checked")).to_have_count(0)
                a.locator("#step-rows [data-prior-share]").first.check()
                a.click('.edit-pages a[href="#notes"]')
                add_test_english(a)
                a.click(PUBLISH_RECIPE)
                expect(a.locator(".party")).to_be_visible()
                visitor = browser.new_page()
                self.assertEqual(visitor.request.get(url).status, 404)
                visitor.goto(a.locator(".party-close").evaluate("a=>a.href"))
                expect(visitor.locator("#step-1 img")).to_have_count(1)
                expect(visitor.locator("#step-2 img")).to_have_count(0)
                self.assertEqual(visitor.request.get(self.live_server_url + private).status, 404)
                self.assertNotIn("PRIVATE STORY", visitor.content())
        self.assertEqual(errors, [])
        self.assertEqual(Memory.objects.filter(public=False, text="PRIVATE STORY").count(), 2)
        self.assertEqual(Page.objects.filter(doc__title="测试菜", doc__cook="测试家人", approved=True).count(), 2)

    def test_write_by_hand(self):
        cache.clear()
        errors = []
        with sync_playwright() as pw, pw.chromium.launch() as browser:
            a = household(browser, self.live_server_url, errors, "manual", "zh-CN", 390)
            a.click("#handwrite")
            a.click('.edit-pages a[href="#recipe"]')
            a.fill("[data-doc=title]", "手写测试")
            expect(a.locator(PRIVATE_SAVE)).to_be_hidden()
            a.fill("[data-key=step]", "TEST STEP")
            a.click('.edit-pages a[href="#notes"]')
            a.click(PRIVATE_SAVE)
            expect(a.locator("#step-1")).to_contain_text("TEST STEP")
            self.assertEqual(browser.new_page().request.get(a.url).status, 404)
        self.assertEqual(errors, [])
        self.assertEqual(Page.objects.get().doc["title"], "手写测试")
