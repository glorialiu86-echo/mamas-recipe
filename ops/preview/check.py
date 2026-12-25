"""Manual smoke test of the restricted site. Never logs the invite or creates accounts."""

from getpass import getpass

from playwright.sync_api import expect, sync_playwright

URL = "https://mamasrecipe.fans"


def run():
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
                assert page.goto(URL + "/signup/").status == 403
                expect(page.locator("#id_family")).to_have_count(0)
                assert page.goto(URL + "/").status == 200
                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
                page.fill("[name=invite]", code)
                page.tap("button")
                expect(page.locator("nav")).to_be_visible(timeout=20000)
                assert page.goto(URL + "/start/").status == 200
                expect(page.locator("#raw")).to_be_visible()
                assert page.goto(URL + "/signup/").status == 200
                expect(page.locator("#id_family")).to_be_visible()
                assert page.goto(URL + "/admin/").status == 404
                print(engine.name, "OK")
            finally:
                browser.close()


if __name__ == "__main__":
    run()
