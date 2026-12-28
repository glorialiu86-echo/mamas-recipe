"""Chinese interview, editable flat import and private revision in a local browser."""

import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.core.cache import cache
from playwright.sync_api import expect, sync_playwright

from .browser import PRIVATE_SAVE, household
from .models import Memory, Page


class InterviewV2(StaticLiveServerTestCase):
    def test_dumplings_from_two_prompts_to_private_revision(self):
        cache.clear()
        dish = {
            "title": "韭菜鸡蛋饺子",
            "cook": "秀兰",
            "relation": "姥姥",
            "country": "中国",
            "region": "山东",
            "city": "烟台",
            "language": "中文",
            "ingredients": [
                {"name": "韭菜", "amount": "一大把（这次实称 218 克）"},
                {"name": "鸡蛋", "amount": "两个"},
                {"name": "饺子皮"},
            ],
            "steps": ["鸡蛋炒散，晾凉再拌入切好的韭菜。", "包好下锅，煮到饺子鼓肚。"],
            "tools": "竹盖帘",
            "conditions": "等水大开",
            "yield_text": "两大盘",
            "storage": "冻硬再装袋",
            "festivals": "冬至, 家常面食",
            "notes": "临包再放盐。\n馅儿别拌早了，容易出水。",
            "memories": "小时候我专挑歪的吃。姥姥笑我：“净挑自己包的！”\n\n现在我还是包不圆。",
        }
        errors = []
        with sync_playwright() as pw, pw.chromium.launch() as browser:
            p = household(browser, self.live_server_url, errors, "dumplings", "zh-CN", 375)
            p.context.grant_permissions(["clipboard-read", "clipboard-write"])
            for stage in ("interview", "export"):
                p.click(f"#{stage}-copy")
                copied = p.evaluate("navigator.clipboard.readText()")
                prompt = Path(__file__).resolve().parents[1] / "static" / f"{stage}-zh.txt"
                self.assertEqual(copied, prompt.read_text(encoding="utf-8-sig"))
            for field in dish:
                self.assertIn(field, copied)

            p.click("#bring")
            raw = json.dumps(dish, ensure_ascii=False, indent=2)
            p.fill("#raw", f"整理好了。\n```json\n{raw}\n```")
            p.click("button[name=import]")
            expect(p.locator("#recipe-editor")).to_be_visible()
            with ThreadPoolExecutor(max_workers=1) as pool:
                for model in (Page, Memory):
                    self.assertFalse(pool.submit(model.objects.exists).result())

            def check_editor(expected):
                p.click('.edit-pages a[href="#family"]')
                expect(p.locator("[data-doc=origin]")).to_have_count(0)
                expect(p.locator("[data-doc=country]")).to_have_value("CN")
                expect(p.locator("[data-doc=language]")).to_have_value("zh")
                for field in ("cook", "relation", "city", "region"):
                    expect(p.locator(f"[data-doc={field}]")).to_have_value(expected[field])
                p.click('.edit-pages a[href="#memories"]')
                expect(p.locator("#edit-memories textarea")).to_have_value(expected["memories"])
                expect(p.locator("#id_pride")).to_have_value("")
                p.click('.edit-pages a[href="#recipe"]')
                expect(p.locator("[data-doc=title]")).to_have_value(expected["title"])
                rows = p.locator("#ingredient-rows .edit-row")
                expect(rows).to_have_count(len(expected["ingredients"]))
                for i, item in enumerate(expected["ingredients"]):
                    expect(rows.nth(i).locator("[data-key=name]")).to_have_value(item["name"])
                    expect(rows.nth(i).locator("[data-key=original]")).to_have_value(
                        item.get("amount", "")
                    )
                steps = p.locator("#step-rows [data-key=step]")
                expect(steps).to_have_count(len(expected["steps"]))
                for i, step in enumerate(expected["steps"]):
                    expect(steps.nth(i)).to_have_value(step)
                portion = p.locator('[data-page="recipe"] [data-doc=yield_text]')
                expect(portion).to_have_value(expected["yield_text"])
                expect(portion).to_have_attribute(
                    "placeholder", "例如：够 3 个人吃、两大盘、约 20 个"
                )
                p.click('.edit-pages a[href="#notes"]')
                expect(p.locator("[data-doc=unknown],[data-doc=substitutes]")).to_have_count(0)
                for key in (
                    "notes",
                    "conditions",
                    "tools",
                    "storage",
                ):
                    expect(p.locator(f"[data-doc={key}]")).to_have_value(expected[key])
                expect(p.locator("#id_festivals")).to_have_value(expected["festivals"])

            check_editor(dish)
            dish["notes"] += "\n剩下的生饺子冻起来。"
            p.fill("[data-doc=notes]", dish["notes"])
            p.click('.edit-pages a[href="#family"]')
            p.click('.edit-pages a[href="#recipe"]')
            dish["yield_text"] = "够 3 个人吃"
            p.fill("[data-doc=yield_text]", dish["yield_text"])
            p.click('.edit-pages a[href="#family"]')
            dish["city"] = "青岛"
            p.fill("[data-doc=city]", dish["city"])
            p.click('.edit-pages a[href="#memories"]')
            dish["memories"] += "姥姥说好吃就行。"
            p.fill("#edit-memories textarea", dish["memories"])
            p.click('.edit-pages a[href="#recipe"]')
            dish["ingredients"][0]["amount"] = "一大把（这次实称 219 克）"
            p.locator("#ingredient-rows [data-key=original]").first.fill(
                dish["ingredients"][0]["amount"]
            )
            p.click('.edit-pages a[href="#notes"]')
            p.click(PRIVATE_SAVE)
            p.wait_for_url("**/r/**")
            self.assertEqual(browser.new_page().request.get(p.url).status, 404)
            p.click('.reading-edits a[href$="?revise=1"]')
            check_editor(dish)
            p.click('.edit-pages a[href="#memories"]')
            expect(p.locator('#edit-memories input[type="checkbox"]')).not_to_be_checked()
        self.assertFalse(Page.objects.get().book.public)
        story = Memory.objects.get()
        self.assertFalse(story.public)
        self.assertEqual(story.text, dish["memories"])
        self.assertEqual(errors, [])
