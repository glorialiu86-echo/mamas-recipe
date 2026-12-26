"""Manual smoke test of the restricted site. Never logs the invite or creates accounts."""

import base64
import json
from getpass import getpass
from io import BytesIO
from pathlib import Path

import zxingcpp
from PIL import Image
from playwright.sync_api import expect, sync_playwright

URL = "https://mamasrecipe.fans"


def check_invitation(page):
    """Exercise the deployed share renderer without creating a household."""
    target = URL + "/spring/"
    assert page.goto(target).status == 200
    page.locator(".postcard .make-card").click()
    preview = page.locator(".card-output img")
    expect(preview).to_be_visible(timeout=20000)
    raw = preview.evaluate("async img => { await img.decode(); return img.src; }")
    prefix, payload = raw.split(",", 1)
    assert prefix == "data:image/png;base64"
    with Image.open(BytesIO(base64.b64decode(payload, validate=True))) as image:
        assert image.width == 1080 and image.format == "PNG"
        assert [tag.text for tag in zxingcpp.read_barcodes(image)] == [target]
        # Check a smaller JPEG, as a proxy for compression during forwarding.
        preview_jpeg = BytesIO()
        image.convert("RGB").resize(
            (720, round(image.height * 720 / image.width)), Image.Resampling.LANCZOS
        ).save(preview_jpeg, "JPEG", quality=75)
        with Image.open(preview_jpeg) as compressed:
            assert [tag.text for tag in zxingcpp.read_barcodes(compressed)] == [target]
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")


def check_regions(page):
    """One browser session, varying only the requested interface language."""
    url = URL + "/regions/?country=CN"
    for lang, province in (
        ("zh-CN", "浙江省"),
        ("en", "Zhejiang"),
        ("es", "Zhejiang"),
        ("it", "Zhejiang"),
        ("fr", "Zhejiang"),
        ("ja", "浙江省"),
        ("pt", "Zhejiang"),
        ("de", "Zhejiang"),
        ("ko", "저장성"),
    ):
        response = page.request.get(url, headers={"Accept-Language": lang})
        assert response.status == 200
        labels = dict(response.json()["items"])
        assert len(labels) == len(set(labels.values())) == 34
        assert labels["CN-ZJ"] == province
        if lang == "it":
            assert labels["CN-SN"] == "Shaanxi" and labels["CN-SX"] == "Shanxi"
            assert labels["CN-XJ"] == "Xinjiang" and labels["CN-XZ"] == "Xizang"
        if lang == "ja":
            assert labels["CN-SN"] == "陝西省" and labels["CN-SX"] == "山西省"


def enter(page, code, expected):
    # Never fill the invite on a redirect or an unrelated form.
    assert page.url == expected
    assert page.locator("form").get_attribute("action") in (None, "", "/")
    try:
        page.fill("[name=invite]", code)
    except Exception:
        raise RuntimeError("Could not fill preview invite") from None
    page.tap("button")
    expect(page.locator("nav")).to_be_visible(timeout=20000)


def check_chat_return(page, code, fixtures):
    """Simulate opening the chat's return address in a different cookie jar."""
    assert page.goto(URL + "/spring/").status == 200
    page.tap(".draw")
    opener = page.locator(".question blockquote:visible").inner_text()
    page.tap(".holiday .btn")
    expect(page.locator(".interview-intro p")).to_have_text(opener)
    prompt = page.input_value("#interview-text")
    assert opener in prompt and code not in prompt
    target = prompt.splitlines()[-1]
    assert target == URL + "/start/#export-copy"
    receiver = page.context.browser.new_page(
        locale="zh-CN", is_mobile=True, has_touch=True, viewport={"width": 320, "height": 740}
    )
    try:
        receiver.set_default_timeout(20000)
        assert receiver.goto(target).status == 403
        enter(receiver, code, target)
        expect(receiver).to_have_url(target)
        expect(receiver.locator("#export-copy")).to_be_in_viewport()
        draft = (fixtures / "gemini-draft.txt").read_text()
        receiver.fill("#raw", draft[:-4])
        receiver.tap("[name=import]")
        expect(receiver.locator("#repair-text")).to_have_count(1)
        correction = receiver.input_value("#repair-text")
        assert "厨房记忆" not in correction and code not in correction
        assert "mama/1" in correction and "没有称重" in correction
        expect(receiver.locator("#raw")).to_have_value("")
        receiver.tap("#raw")
        receiver.keyboard.insert_text(draft)
        expect(receiver.locator("#raw")).to_have_value(draft)
        receiver.tap("[name=import]")
        expect(receiver.locator("h1")).to_have_text("厨房记忆")
        expect(receiver.locator("#guest-access")).to_be_visible()
        receiver.wait_for_load_state()
        receiver.context.set_offline(True)
        receiver.tap("#device-copy summary")
        with receiver.expect_download() as downloaded:
            receiver.tap("#draft-download")
        file = downloaded.value
        assert file.suggested_filename == "mama-draft.txt"
        text = file.path().read_text()
        assert code not in text
        doc = json.loads(text)
        assert set(doc) == {"format", "recipe"} and doc["format"] == "mama/1"
        assert doc["recipe"]["title"] == "厨房记忆" and "pride" not in doc["recipe"]
        # The first browser still has its own session. Only send the synthetic document.
        assert page.url.startswith(URL + "/start/")
        page.set_input_files(
            "input[name=document]",
            dict(name=file.suggested_filename, mimeType="text/plain", buffer=text.encode()),
        )
        page.tap("[name=import]")
        expect(page.locator("h1")).to_have_text("厨房记忆")
        expect(page.locator("#guest-access")).to_be_visible()
        assert json.loads(page.input_value("#draft-text")) == doc
        assert receiver.evaluate("document.documentElement.scrollWidth <= innerWidth")
    finally:
        receiver.context.close()


def run():
    root = Path(__file__).resolve().parents[2]
    code = getpass("Preview invite: ")
    with sync_playwright() as tool:
        for engine in (tool.chromium, tool.webkit):
            browser = engine.launch()
            try:
                page = browser.new_page(
                    is_mobile=True,
                    has_touch=True,
                    locale="zh-CN",
                    viewport={"width": 390, "height": 844},
                )
                page.set_default_timeout(20000)
                for protected in ("/signup/", "/record/", "/mine/", "/community/", "/terms/"):
                    assert page.goto(URL + protected).status == 403, protected
                expect(page.locator("#id_family")).to_have_count(0)
                assert page.goto(URL + "/").status == 200
                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
                enter(page, code, URL + "/")
                for asset in (
                    "static/album.js",
                    "static/photos.js",
                    "static/cover.js",
                    "static/album.css",
                    "static/postcard.js",
                    "static/posters.js",
                    "static/posters.css",
                    "static/seg/worker.js",
                ):
                    response = page.request.get(f"{URL}/{asset}")
                    assert (
                        response.status == 200 and response.body() == (root / asset).read_bytes()
                    ), asset
                for suffix in ("person.onnx", "ort-wasm-simd-threaded.wasm"):
                    asset = "static/seg/" + suffix
                    response = page.request.head(f"{URL}/{asset}")
                    assert response.status == 200
                    if (
                        "content-length" in response.headers
                        and "content-encoding" not in response.headers
                    ):
                        assert (
                            int(response.headers["content-length"]) == (root / asset).stat().st_size
                        )
                    if suffix.endswith(".wasm"):
                        assert response.headers["content-type"].startswith("application/wasm")
                assert page.goto(URL + "/terms/").status == 200
                expect(page.locator("#photos")).to_be_visible()
                expect(page.locator("article")).to_contain_text("2026-12-25.2")
                assert page.goto(URL + "/start/").status == 200
                expect(page.locator("#raw")).to_be_visible()
                fixtures = root / "kitchen" / "fixtures"
                if engine.name == "chromium":
                    page.fill("#raw", (fixtures / "chatgpt-split-draft.txt").read_text())
                    title = "回家小碗"
                else:
                    page.set_input_files("input[name=document]", fixtures / "gemini-draft.txt")
                    title = "厨房记忆"
                page.click("button[name=import]")
                expect(page.locator("h1")).to_have_text(title)
                page.click('nav a[href="#keep"]')
                page.click("details:has(button[value=signup]) summary")
                expect(page.locator("#id_authority")).not_to_be_checked()
                page.select_option("#id_country", "CN")
                expect(page.locator("datalist option")).to_have_count(34)
                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
                assert page.goto(URL + "/signup/").status == 200
                expect(page.locator("#id_family")).to_be_visible()
                assert page.goto(URL + "/admin/").status == 404
                check_regions(page)
                check_invitation(page)
                check_chat_return(page, code, fixtures)
                assert page.goto(URL + "/start/").status == 200
                page.select_option(".locale", "ja")
                expect(page.locator("#export-copy")).to_contain_text("レシピをまとめる")
                interview = page.locator("#interview-text").input_value()
                assert interview.startswith("最初の質問から日本語")
                assert "レシピをまとめる" in interview
                assert "$schema" in page.locator("#export-text").input_value()
                raw = (fixtures / "gemini-ja-zh.txt").read_text()
                page.fill("#raw", raw)
                page.select_option(".locale", "fr")
                expect(page.locator("#language-status")).to_contain_text("français")
                expect(page.locator("html")).to_have_attribute("lang", "ja")
                expect(page.locator("#raw")).to_have_value(raw)
                page.click("button[name=import]")
                expect(page.locator("html")).to_have_attribute("lang", "fr")
                expect(page.locator("h1")).to_have_text("拌黄瓜")
                expect(page.locator("#recipe")).to_contain_text("两根手指捏一撮")
                expect(page.locator("#id_pride")).to_have_count(0)
                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
                print(engine.name, "OK")
            finally:
                browser.close()


if __name__ == "__main__":
    run()
