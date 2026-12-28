"""Manual smoke test of the open site. Never creates accounts."""

import base64
from io import BytesIO
from pathlib import Path

import zxingcpp
from PIL import Image
from playwright.sync_api import expect, sync_playwright

URL = "https://mamasrecipe.fans"


def check_spring_card(page):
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


def check_sign_in(page):
    """Private pages still require a family login."""
    for path in (
        "/mine/",
        "/community/",
        "/start/#export-copy",
        "/start/?blank=1",
        "/start/?import=1",
        "/record/",
    ):
        assert page.goto(URL + path).status == 200
        destination = path if path in ("/mine/", "/community/") else "/record/"
        assert page.url.startswith(URL + "/login/?next=" + destination)
        expect(page.locator("#id_username")).to_be_visible()
        expect(page.locator("#raw, #recipe, #guest-access")).to_have_count(0)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.tap('.account-actions a[href^="/signup/"]')
    expect(page.locator("#id_authority")).not_to_be_checked()
    page.select_option("#id_country", "CN")
    expect(page.locator("datalist option")).to_have_count(34)


def run():
    root = Path(__file__).resolve().parents[2]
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
                for path in ("/signup/", "/"):
                    response = page.goto(URL + path)
                    assert response.status == 200 and page.url == URL + path
                    assert ("noindex" in response.headers["x-robots-tag"]) == (path == "/signup/")
                    expect(
                        page.locator("#id_family" if path == "/signup/" else "nav")
                    ).to_be_visible()
                    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
                for asset in (
                    "static/album.js",
                    "static/photos.js",
                    "static/cover.js",
                    "static/album.css",
                    "static/postcard.js",
                    "static/posters.js",
                    "static/posters.css",
                    "static/seg/matting.js",
                ):
                    response = page.request.get(f"{URL}/{asset}")
                    assert (
                        response.status == 200 and response.body() == (root / asset).read_bytes()
                    ), asset
                for suffix in ("modnet.onnx", "ort-wasm-simd-threaded.wasm"):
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
                expect(page.locator("article")).to_contain_text("2026-12-27.3")
                check_sign_in(page)
                assert page.goto(URL + "/admin/").status == 404
                check_regions(page)
                check_spring_card(page)
                print(engine.name, "OK")
            finally:
                browser.close()


if __name__ == "__main__":
    run()
