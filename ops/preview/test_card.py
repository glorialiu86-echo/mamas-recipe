from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from playwright.sync_api import expect, sync_playwright

from .card import ROOT, render


class OfflineCard(TestCase):
    def test_offline_prompts(self):
        with TemporaryDirectory() as tmp, sync_playwright() as pw:
            path = Path(tmp) / "family.html"
            path.write_text(render())
            for engine in (pw.chromium, pw.webkit):
                with engine.launch() as browser:
                    for mode in ("copy", "missing", "pending", "noscript"):
                        with self.subTest(browser=engine.name, mode=mode):
                            self.read(browser, mode, path.as_uri())

    def read(self, browser, mode, url):
        p = browser.new_page(
            locale="zh-CN",
            viewport={"width": 320, "height": 740},
            is_mobile=True,
            has_touch=True,
            java_script_enabled=mode != "noscript",
        )
        requests = []
        p.on("request", lambda req: requests.append(req.url))
        p.set_default_timeout(5000)
        p.add_init_script(
            """
            const methods = {
              copy: {writeText: async text => { window.copied = text; }},
              pending: {writeText: () => new Promise(()=>{})}
            };
            Object.defineProperty(navigator, "clipboard", {value:methods['%s']});
        """
            % mode
        )
        try:
            p.goto(url)
            expect(p.locator("a")).to_have_attribute(
                "href", "https://mamasrecipe.fans/start/?import=1"
            )
            for i, action in enumerate(("interview", "export")):
                expected = (ROOT / f"static/{action}-zh.txt").read_text(encoding="utf-8-sig")
                box = p.locator("section").nth(i)
                field = box.locator("textarea")
                self.assertEqual(field.input_value(), expected)
                if mode == "noscript":
                    expect(box.locator("button")).to_be_hidden()
                    box.locator("summary").tap()
                    expect(field).to_be_visible()
                else:
                    box.locator("button").tap()
                    if mode == "copy":
                        self.assertEqual(p.evaluate("window.copied"), expected)
                    else:
                        expect(field).to_be_visible()
                        self.assertTrue(
                            field.evaluate(
                                "el=>el.selectionStart===0 && el.selectionEnd===el.value.length"
                            )
                        )
                self.assertTrue(p.evaluate("document.documentElement.scrollWidth<=innerWidth"))
            self.assertFalse([r for r in requests if r.startswith(("http:", "https:"))])
        finally:
            p.context.close()
