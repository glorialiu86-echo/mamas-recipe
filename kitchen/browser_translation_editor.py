"""Author translations from the live editor through private and public versions."""

import json
from pathlib import Path

from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.core.cache import cache
from playwright.sync_api import expect, sync_playwright

from .browser import (
    PRIVATE_SAVE,
    PUBLISH_RECIPE,
    household,
    numbered_translation,
    open_pride,
    sample_cover,
)
from .locales import LANGUAGES
from .models import Page
from .translations import lines


class TranslationEditor(StaticLiveServerTestCase):
    def test_import_edit_translate_revise_publish(self):
        cache.clear()
        errors = []
        raw = (Path(__file__).parent / "fixtures/chatgpt-measures.txt").read_text()
        story = "第一次回家时，她把花碗留给了我。"
        title = "花碗拌饭"
        notes = '.edit-pages a[href="#notes"]'
        with sync_playwright() as pw, pw.chromium.launch() as browser:
            owner = household(browser, self.live_server_url, errors, "lingua", "zh-CN", 320)
            owner.context.grant_permissions(["clipboard-read", "clipboard-write"])
            owner.goto(self.live_server_url + "/record/?import=1")
            owner.fill("#raw", raw)
            owner.click("button[name=import]")
            owner.fill("#id_relation", "阿姨")
            open_pride(owner)
            owner.fill("#id_pride", "我最爱的花碗！")
            owner.fill("#edit-memories textarea", story)
            owner.uncheck("[name=publish_memories]")
            sample_cover(owner)
            owner.click(notes)
            translation = owner.locator("#translation-page")
            expect(translation).to_be_hidden()
            expect(owner.locator("[data-reply-language=en]")).to_be_hidden()
            expect(owner.locator(PRIVATE_SAVE)).to_be_visible()
            owner.click(PUBLISH_RECIPE)
            expect(translation).to_be_visible()
            expect(translation).to_contain_text("欢迎分享给全世界")
            expect(owner.locator(PRIVATE_SAVE)).to_be_visible()
            expect(translation.locator("#editor-other, [data-copy-language=other]")).to_be_hidden()
            optional = translation.locator("#optional-translations summary")
            expect(translation.locator("[data-reply-language=en]")).to_be_visible()
            expect(translation.locator("[data-reply-language=fr]")).to_be_hidden()
            optional.click()
            for language, _ in LANGUAGES:
                if language != "zh-hans":
                    row = translation.locator(f"[data-language={language}]")
                    expect(row.locator(f"[data-copy-language={language}]")).to_be_visible()
                    expect(row.locator(f"textarea[data-reply-language={language}]")).to_be_visible()
            expect(translation.locator("[data-reply-language=zh]")).to_be_hidden()
            owner.click(PUBLISH_RECIPE)
            expect(owner.locator("#reply-status-en")).to_be_visible()
            expect(owner.locator("#reply-status-en")).to_contain_text("英文")
            owner.click("[data-copy-language=en]")
            self.assertIn("小碗拌饭", owner.evaluate("navigator.clipboard.readText()"))
            owner.click("#translation-back")
            expect(translation).to_be_hidden()
            expect(owner.locator(PRIVATE_SAVE)).to_be_visible()
            owner.click('.edit-pages a[href="#recipe"]')
            owner.fill("#id_missing_title", title)
            owner.click(notes)
            owner.click(PUBLISH_RECIPE)
            owner.click("[data-copy-language=en]")
            copied = owner.evaluate("navigator.clipboard.readText()")
            self.assertIn("(en)", copied)
            self.assertNotIn(story, copied)
            self.assertNotIn("小碗拌饭", copied)
            source = lines(
                {
                    **json.loads(raw)["recipe"],
                    "title": title,
                    "pride": "我最爱的花碗！",
                    "relation": "阿姨",
                }
            )
            self.assertTrue(copied.endswith("\n" + numbered_translation("en", source)))
            self.assertTrue(owner.evaluate("document.documentElement.scrollWidth <= innerWidth"))

            owner.click("[data-copy-language=fr]")
            french_prompt = owner.evaluate("navigator.clipboard.readText()")
            self.assertIn("(fr)", french_prompt)
            self.assertTrue(french_prompt.endswith("\n" + numbered_translation("fr", source)))
            bundle = {lang: [f"{lang} {text}" for text in source] for lang in ("en", "fr")}
            english = owner.locator("[data-language=en] textarea[lang=en]")
            french = owner.locator("[data-language=fr] textarea[lang=fr]")
            edit_en = owner.locator("[data-edit-language=en]")
            edit_fr = owner.locator("[data-edit-language=fr]")
            reply_en = owner.locator("[data-reply-language=en]")
            reply_fr = owner.locator("[data-reply-language=fr]")
            reply_en.fill('{"en":["cut off"')
            expect(owner.locator("#reply-status-en")).to_be_visible()
            reply_fr.fill('{"fr":["one"]}')
            expect(owner.locator("#reply-status-fr")).to_contain_text("收到 1 条")
            bundle["fr"][1] = 'Mon bol "fleuri" !\n\nC’est mon préféré.'
            blocks = [f"[fr:{i}] {text}" for i, text in enumerate(bundle["fr"], 1)]
            reply_fr.fill("\n".join([blocks[0], *blocks[2:]]))
            expect(owner.locator("#reply-status-fr")).to_contain_text("[fr:2]")
            expect(edit_fr).to_be_hidden()
            reply_fr.fill("\n".join([*blocks, blocks[0]]))
            expect(owner.locator("#reply-status-fr")).to_contain_text("[fr:1]")
            expect(edit_fr).to_be_hidden()
            expect(owner.locator("#reply-status-en")).to_be_visible()
            # Two independent AI conversations may finish in the opposite order.
            reply_fr.fill("\n".join(reversed(blocks)))
            expect(edit_fr).to_be_visible()
            expect(edit_en).to_be_hidden()
            expect(reply_en).to_have_value('{"en":["cut off"')
            expect(owner.locator("#reply-status-fr")).to_be_hidden()
            expect(reply_fr).to_have_attribute("placeholder", "✓ 已添加")
            expect(owner.locator("#reply-status-en")).to_be_visible()
            # Older AI conversations may still return a JSON envelope with curly quotes.
            bundle["en"][1] = 'My "favorite" bowl!\nAlways.'
            old_reply = json.dumps(bundle["en"], ensure_ascii=False)[1:-1].replace("\\", "\\\\")
            reply_en.fill("{“en”:" + old_reply + "}")
            expect(reply_en).to_have_attribute("placeholder", "✓ 已添加")
            expect(owner.locator("#reply-status-en")).to_be_hidden()
            expect(edit_en).to_be_visible()
            expect(edit_fr).to_be_visible()
            expect(english).to_have_count(0)
            expect(french).to_have_count(0)
            edit_fr.click()
            expect(french.first).to_have_value(bundle["fr"][0])
            expect(french.nth(1)).to_have_value(bundle["fr"][1])
            edit_en.click()
            expect(english).to_have_count(len(source))
            bundle["en"][0] = "Rice in a floral bowl"
            english.first.fill(bundle["en"][0])
            expect(french.first).to_be_visible()
            expect(french.first).to_have_value(bundle["fr"][0])
            self.assertTrue(owner.evaluate("document.documentElement.scrollWidth <= innerWidth"))
            owner.fill("[data-reply-language=ja]", '{"ja":["unfinished"')
            expect(owner.locator("#reply-status-ja")).to_be_visible()
            expect(owner.locator("#draft-translations")).to_contain_text("2 份")
            owner.click(PRIVATE_SAVE)
            expect(owner.locator("#release")).to_be_visible()
            private_bundle = {lang: values.copy() for lang, values in bundle.items()}
            reader = browser.new_page(locale="fr")
            self.assertEqual(reader.request.get(owner.url).status, 404)

            owner.click("#release")
            owner.click('.edit-pages a[href="#recipe"]')
            expect(owner.locator("[name=use_private_cover]")).to_have_count(0)
            open_pride(owner)
            expect(owner.locator("[name=publish_memories]")).to_be_checked()
            owner.uncheck("[name=publish_memories]")
            owner.click(notes)
            expect(translation).to_be_hidden()
            owner.click(PUBLISH_RECIPE)
            expect(translation).to_be_visible()
            owner.click("[data-copy-language=en]")
            self.assertNotIn(story, owner.evaluate("navigator.clipboard.readText()"))
            expect(french).to_have_count(0)
            expect(edit_fr).to_be_hidden()
            optional.click()
            edit_en.click()
            expect(english.first).to_have_value(bundle["en"][0])
            edit_fr.click()
            expect(french.first).to_have_value(bundle["fr"][0])
            bundle["fr"][0] = "Riz dans un bol fleuri"
            owner.set_input_files(
                "[data-file-language=fr]",
                {
                    "name": "translations.txt",
                    "mimeType": "text/plain",
                    "buffer": numbered_translation("fr", bundle["fr"]).encode(),
                },
            )
            expect(french).to_have_count(0)
            edit_fr.click()
            expect(french.first).to_have_value(bundle["fr"][0])
            # Broken optional languages and rejected replacements cannot
            # block publication or wipe a previously accepted translation.
            owner.fill("[data-reply-language=ja]", "[ja:1] unfinished")
            expect(owner.locator("#reply-status-ja")).to_contain_text("跳过")
            wrong = bundle["fr"].copy()
            wrong[0] += " 999 kg"
            owner.fill("[data-reply-language=de]", numbered_translation("de", wrong))
            reply_fr.fill(numbered_translation("fr", wrong))
            expect(owner.locator("#reply-status-fr")).to_contain_text("沿用")
            reply_en.fill('{"en":["unfinished"')
            expect(owner.locator("#reply-status-en")).to_contain_text("沿用")
            optional.click()
            expect(french.first).to_be_hidden()
            expect(edit_en).to_be_visible()
            owner.click(PUBLISH_RECIPE)
            expect(owner.locator(".party")).to_be_visible()
            reader.goto(owner.locator(".party-close").evaluate("a => a.href"))
            expect(reader.locator(".dish-title")).to_contain_text(bundle["fr"][0])
            expect(reader.locator("body")).not_to_contain_text(story)
        private, published = Page.objects.order_by("number")
        self.assertFalse(private.approved)
        self.assertEqual(lines(private.doc), source)
        self.assertEqual(private.translations, private_bundle)
        self.assertTrue(published.approved)
        self.assertNotEqual(private.portrait_id, published.portrait_id)
        self.assertFalse(private.portrait.memory.public)
        self.assertTrue(published.portrait.memory.public)
        self.assertEqual(published.translations, bundle)
        self.assertEqual(errors, [])

    def test_each_original_accepts_all_other_languages_independently(self):
        cache.clear()
        errors = []
        # Synthetic title, handwritten pride, tool, ingredient and step in reading order.
        words = {
            "zh": ["热米饭", "粒粒分明", "铁锅", "米", "煮五分钟。"],
            "en": ["Hot rice", "Separate grains", "Pot", "Rice", "Cook for five minutes."],
            "es": ["Arroz caliente", "Granos sueltos", "Olla", "Arroz", "Cocer cinco minutos."],
            "it": [
                "Riso caldo",
                "Chicchi separati",
                "Pentola",
                "Riso",
                "Cuocere per cinque minuti.",
            ],
            "fr": ["Riz chaud", "Grains séparés", "Marmite", "Riz", "Cuire cinq minutes."],
            "ja": ["温かいご飯", "粒が立つ", "鍋", "米", "5 分炊く。"],
            "pt": [
                "Arroz quente",
                "Grãos soltos",
                "Panela",
                "Arroz",
                "Cozinhar por cinco minutos.",
            ],
            "de": ["Heißer Reis", "Lockere Körner", "Topf", "Reis", "Fünf Minuten kochen."],
            "ko": ["따뜻한 밥", "고슬고슬한 밥", "냄비", "쌀", "5분간 익힌다."],
        }
        # Yield, relationship and two independent festival labels follow the method.
        details = {
            "zh": ["2 碗", "阿姨", "春节", "冬至"],
            "en": ["2 bowls", "Aunt", "Lunar New Year", "Winter Solstice"],
            "es": ["2 cuencos", "Tía", "Año Nuevo lunar", "Solsticio de invierno"],
            "it": ["2 ciotole", "Zia", "Capodanno lunare", "Solstizio d’inverno"],
            "fr": ["2 bols", "Tante", "Nouvel An lunaire", "Solstice d’hiver"],
            "ja": ["2 杯", "おば", "春節", "冬至"],
            "pt": ["2 tigelas", "Tia", "Ano Novo Lunar", "Solstício de inverno"],
            "de": ["2 Schalen", "Tante", "Mondneujahr", "Wintersonnenwende"],
            "ko": ["2 그릇", "이모", "설날", "동지"],
        }
        for code in words:
            words[code].extend(details[code])
        with sync_playwright() as pw, pw.chromium.launch() as browser:
            p = household(browser, self.live_server_url, errors, "nine", "zh-CN", 320)
            p.context.grant_permissions(["clipboard-read", "clipboard-write"])
            # Copy rendered text across tabs. The clipboard can lose both
            # Markdown brackets and paragraph boundaries before the paste.
            with p.expect_popup() as popup:
                p.evaluate("window.open('about:blank'); void 0")
            answer = popup.value
            answer.set_content("<div id='answer'></div>")
            p.bring_to_front()
            self.assertCountEqual([locale.split("-")[0] for locale, _ in LANGUAGES], words)
            for locale, _ in LANGUAGES:
                original = locale.split("-")[0]
                with self.subTest(original=original):
                    title, pride, tool, ingredient, step, portion, relation, *festivals = words[
                        original
                    ]
                    recipe = dict(
                        language=original,
                        title=title,
                        tools=tool,
                        yield_text=portion,
                        festivals=festivals,
                        cook="TEST",
                        country="CN",
                        region="浙江",
                        ingredients=[dict(name=ingredient, amount="100", unit="g")],
                        steps=[step],
                    )
                    p.goto(self.live_server_url + "/record/?import=1")
                    p.select_option(".locale", locale)
                    expect(p.locator("html")).to_have_attribute("lang", locale)
                    p.fill(
                        "#raw",
                        json.dumps({"format": "mama/1", "recipe": recipe}, ensure_ascii=False),
                    )
                    p.click("button[name=import]")
                    p.fill("#id_relation", relation)
                    open_pride(p)
                    p.fill("#id_pride", pride)
                    sample_cover(p)
                    p.click('.edit-pages a[href="#notes"]')
                    p.click(PUBLISH_RECIPE)
                    p.click("#optional-translations summary")
                    targets = [code for code in words if code != original]
                    expect(p.locator(f"[data-language={original}]")).to_be_hidden()
                    expect(p.locator("[data-reply-language]:visible")).to_have_count(len(targets))
                    for code in targets:
                        p.click(f"[data-copy-language={code}]")
                        request = p.evaluate("navigator.clipboard.readText()")
                        self.assertIn(f"from {original} into ", request)
                        self.assertIn(f"({code})", request)
                        expected = numbered_translation(code, words[original])
                        self.assertTrue(request.endswith("\n" + expected), request)
                    for code in reversed(targets):
                        field = p.locator(f"[data-reply-language={code}]")
                        expect(field).to_have_value("")
                        flattened = " ".join(
                            f"{code}:{i} {text}" for i, text in enumerate(words[code], 1)
                        )
                        answer.bring_to_front()
                        answer.evaluate(
                            """text => {
                                const box = document.getElementById("answer");
                                box.textContent = text;
                                getSelection().selectAllChildren(box);
                            }""",
                            flattened,
                        )
                        answer.keyboard.press("ControlOrMeta+c")
                        p.bring_to_front()
                        self.assertEqual(p.evaluate("navigator.clipboard.readText()"), flattened)
                        field.click()
                        p.keyboard.press("ControlOrMeta+v")
                        expect(field).to_have_attribute("aria-invalid", "false")
                        expect(p.locator(f"[data-edit-language={code}]")).to_be_visible()
                    for code in targets:
                        p.click(f"[data-edit-language={code}]")
                    for code in targets:
                        fields = p.locator(f"[data-lines={code}] textarea")
                        self.assertEqual(
                            fields.evaluate_all("rows => rows.map(row => row.value)"), words[code]
                        )
                    self.assertTrue(
                        p.evaluate("document.documentElement.scrollWidth <= innerWidth")
                    )
                    # Reflow the handwritten line after all eight replies have arrived.
                    p.click("#translation-back")
                    open_pride(p)
                    wrapped = pride[:2] + "\n" + pride[2:]
                    p.fill("#id_pride", wrapped)
                    p.click('.edit-pages a[href="#notes"]')
                    p.click(PRIVATE_SAVE)
                    p.click("#release")
                    open_pride(p)
                    expect(p.locator("#id_pride")).to_have_value(wrapped)
                    p.click('.edit-pages a[href="#notes"]')
                    p.click(PUBLISH_RECIPE)
                    expect(p.locator("[data-copy-language][data-added]")).to_have_count(8)
                    p.click(PUBLISH_RECIPE)
                    expect(p.locator(".party, .dish-title").first).to_be_visible()
        self.assertEqual(Page.objects.count(), 18)
        for page in Page.objects.all():
            original = page.doc["language"]
            bundle = {k: v for k, v in words.items() if k != original}
            self.assertEqual(page.translations, bundle)
            if page.approved:
                for code, values in bundle.items():
                    response = self.client.get(page.get_absolute_url(), {"read": code})
                    self.assertEqual(
                        response.context["p"].localized, dict(zip(lines(page.doc), values))
                    )
        self.assertEqual(errors, [])

    def test_restore_translation_work_across_history_and_reload_until_saved(self):
        cache.clear()
        errors = []
        raw = (Path(__file__).parent / "fixtures/chatgpt-measures.txt").read_text()
        pride = "这是我的\n花碗拌饭。"
        source = lines({**json.loads(raw)["recipe"], "pride": pride, "relation": "阿姨"})
        bundle = {code: [f"{code} {text}" for text in source] for code in ("en", "fr")}
        pending = "[ja:1] partial-reply-unique\n[ja:2] まだ途中"
        notes = '.edit-pages a[href="#notes"]'
        with sync_playwright() as pw, pw.chromium.launch() as browser:
            p = household(browser, self.live_server_url, errors, "history", "zh-CN", 320)
            p.goto(self.live_server_url + "/record/?import=1")
            p.fill("#raw", raw)
            p.click("button[name=import]")
            p.fill("#id_relation", "阿姨")
            sample_cover(p)
            p.click(notes)
            p.click(PRIVATE_SAVE)
            # Start from a GET revision with a saved cover so reload needs no form resubmission.
            p.click("#release")
            open_pride(p)
            p.fill("#id_pride", pride)
            p.click(notes)
            p.click(PUBLISH_RECIPE)
            translation = p.locator("#translation-page")
            optional = p.locator("#optional-translations summary")
            optional.click()
            for code, texts in bundle.items():
                p.fill(f"[data-reply-language={code}]", numbered_translation(code, texts))
            p.click("[data-edit-language=en]")
            bundle["en"][0] = "Hand-edited title"
            p.locator("[data-lines=en] textarea").first.fill(bundle["en"][0])
            pending_field = p.locator("[data-reply-language=ja]")
            pending_field.fill(pending)
            expect(p.locator("#reply-status-ja")).to_be_visible()

            def check_work():
                expect(translation).to_be_visible()
                if not pending_field.is_visible():
                    optional.click()
                expect(pending_field).to_have_value(pending)
                for code, texts in bundle.items():
                    fields = p.locator(f"[data-lines={code}] textarea")
                    if not fields.first.is_visible():
                        p.click(f"[data-edit-language={code}]")
                    self.assertEqual(
                        fields.evaluate_all("rows => rows.map(row => row.value)"), texts
                    )

            p.click("#translation-back")
            expect(p.locator("[data-page=notes]")).to_be_visible()
            p.click(PUBLISH_RECIPE)
            check_work()
            p.go_back()
            expect(p.locator("[data-page=notes]")).to_be_visible()
            p.go_forward()
            check_work()
            p.reload()
            check_work()
            draft_keys = "Object.keys(sessionStorage).filter(key => key.startsWith('mama-editor:'))"
            self.assertTrue(p.evaluate(draft_keys))
            p.click("#translation-back")
            open_pride(p)
            expect(p.locator("#id_pride")).to_have_value(pride)
            p.click(notes)
            p.click(PUBLISH_RECIPE)
            check_work()
            p.click(PRIVATE_SAVE)
            expect(p.locator("#release")).to_be_visible()
            self.assertEqual(p.evaluate(draft_keys), [])
            p.click("#release")
            p.click(notes)
            p.click(PUBLISH_RECIPE)
            optional.click()
            expect(pending_field).to_have_value("")
            expect(p.locator("[data-copy-language][data-added]")).to_have_count(2)
        saved = Page.objects.get(number=2)
        self.assertEqual(saved.doc["pride"], pride)
        self.assertEqual(saved.translations, bundle)
        self.assertEqual(errors, [])

    def test_import_reload_keeps_text_drafts_separate(self):
        raw = (Path(__file__).parent / "fixtures/chatgpt-measures.txt").read_text()
        other = raw.replace("小碗拌饭", "另一道菜")
        pride = "一大碗！"
        source = lines({**json.loads(raw)["recipe"], "pride": pride, "relation": "阿姨"})
        with sync_playwright() as pw:
            for engine in (pw.chromium, pw.webkit):
                cache.clear()
                errors = []
                with engine.launch() as browser:
                    p = household(browser, self.live_server_url, errors, engine.name, "zh-CN", 375)

                    def load(text):
                        p.goto(self.live_server_url + "/record/?import=1")
                        p.fill("#raw", text)
                        p.click("button[name=import]")
                        expect(p.locator("#recipe-editor")).to_be_visible()

                    load(raw)
                    p.fill("#id_relation", "阿姨")
                    open_pride(p)
                    p.fill("#id_pride", pride)
                    p.uncheck("[name=publish_memories]")
                    p.fill("#memory-rows textarea", "第一次吃到这道菜")
                    sample_cover(p)
                    p.click('.edit-pages a[href="#notes"]')
                    p.click(PUBLISH_RECIPE)
                    p.click("#optional-translations summary")
                    for locale, _ in LANGUAGES:
                        code = locale.split("-")[0]
                        if code != "zh":
                            p.fill(
                                f"[data-reply-language={code}]",
                                numbered_translation(code, [f"{code} {s}" for s in source]),
                            )
                    added = p.locator("[data-copy-language][data-added]")
                    expect(added).to_have_count(8)
                    p.reload()
                    expect(p.locator("#translation-page")).to_be_visible()
                    expect(added).to_have_count(8)
                    expect(p.locator("#draft-status")).to_contain_text("照片")
                    p.click("#translation-back")
                    open_pride(p)
                    expect(p.locator("[name=publish_memories]")).not_to_be_checked()
                    expect(p.locator("#memory-rows textarea")).to_have_value("第一次吃到这道菜")
                    load(other)
                    expect(p.locator("#id_relation")).to_have_value("")
                    expect(added).to_have_count(0)
                    load(raw)
                    expect(added).to_have_count(8)
                    p.goto(self.live_server_url + "/mine/account/")
                    p.click('form[action="/logout/"] button')
                    expect(p).to_have_url(self.live_server_url + "/")
                    self.assertFalse(
                        p.evaluate("JSON.stringify(sessionStorage).includes('一大碗')")
                    )
                    self.assertEqual(errors, [])
        self.assertFalse(Page.objects.exists())

    def test_four_pages_keep_edits_through_reload_navigation_and_private_save(self):
        for engine in ("chromium", "webkit"):
            with self.subTest(engine=engine):
                cache.clear()
                self.check_four_pages(engine)

    def check_four_pages(self, engine):
        errors = []
        login = f"steps-{engine}"
        family = {
            "cook": "测试阿姨",
            "relation": "姨妈",
            "country": "CN",
            "region": "浙江",
            "city": "杭州",
            "language": "zh",
        }
        recipe = {"title": "芝麻拌饭", "yield_text": "两小碗"}
        notes = {
            "notes": "趁热拌。\n留一点芝麻。",
            "tools": "木勺",
            "conditions": "小火",
            "storage": "冷藏",
        }
        story = "周末总在家里拌饭。"
        pride = "我最爱的\n芝麻拌饭！"
        ingredients = [
            {"name": "白米饭", "original": "一碗"},
            {"name": "芝麻", "amount": "12", "unit": "g", "basis": "measured"},
        ]
        steps = ["盛饭。", "拌入芝麻。"]
        with sync_playwright() as pw, getattr(pw, engine).launch() as browser:
            p = household(browser, self.live_server_url, errors, login, "zh-CN", 375)
            p.click("#handwrite")
            rows = p.locator("#ingredient-rows .edit-row")
            instructions = p.locator("#step-rows [data-key=step]")
            share = p.locator("#edit-memories [name=publish_memories]")

            def check(page, *, new_revision=False):
                expect(p.locator(f"[data-page={page}]")).to_be_visible()
                values = {"family": family, "recipe": recipe, "notes": notes}.get(page, {})
                for key, value in values.items():
                    expect(p.locator(f"[data-doc={key}]")).to_have_value(value)
                if page == "recipe":
                    expect(rows).to_have_count(len(ingredients))
                    for i, ingredient in enumerate(ingredients):
                        for key, value in ingredient.items():
                            expect(rows.nth(i).locator(f"[data-key={key}]")).to_have_value(value)
                    expect(instructions).to_have_count(len(steps))
                    for i, text in enumerate(steps):
                        expect(instructions.nth(i)).to_have_value(text)
                elif page == "memories":
                    expect(p.locator("#edit-memories textarea")).to_have_value(story)
                    expect(p.locator("#id_pride")).to_have_value(pride)
                    expect(share).to_be_checked(checked=new_revision)
                elif page == "notes":
                    expect(p.locator("#id_festivals")).to_have_value("春节, 冬至")

            for key, value in family.items():
                field = p.locator(f"[data-doc={key}]")
                if key in ("country", "language"):
                    field.select_option(value)
                else:
                    field.fill(value)
            p.reload()
            check("family")

            p.click("#next-page")
            for key, value in recipe.items():
                p.fill(f"[data-doc={key}]", value)
            rows.first.locator("[data-key=name]").fill("米饭")
            p.click("#new-ingredient")
            for i, ingredient in enumerate(ingredients):
                for key, value in ingredient.items():
                    field = rows.nth(i).locator(f"[data-key={key}]")
                    if key == "basis":
                        field.select_option(value)
                    else:
                        field.fill(value)
            instructions.first.fill(steps[0])
            p.click("#new-step")
            instructions.last.fill(steps[1])
            sample_cover(p)
            p.click("#next-page")
            p.go_back()
            expect(p.locator(".upload-preview")).to_be_visible()
            self.assertEqual(p.locator("#id_image").evaluate("el => el.files.length"), 1)
            p.reload()
            check("recipe")
            expect(p.locator("#draft-status")).to_contain_text("重新选择")
            self.assertEqual(p.locator("#id_image").evaluate("el => el.files.length"), 0)

            p.click("#next-page")
            p.fill("#edit-memories textarea", story)
            p.fill("#id_pride", pride)
            expect(share).to_be_checked()
            share.uncheck()
            p.reload()
            check("memories")

            p.click("#next-page")
            for key, value in notes.items():
                p.fill(f"[data-doc={key}]", value)
            p.fill("#id_festivals", "春节, 冬至")
            p.reload()
            check("notes")
            for name in ("memories", "recipe", "family"):
                p.go_back()
                check(name)
            for name in ("recipe", "memories", "notes"):
                p.go_forward()
                check(name)
            sample_cover(p)
            p.click("#next-page")
            p.click("#next-page")
            p.click(PRIVATE_SAVE)
            expect(p.locator("#release")).to_be_visible()
            saved_url = p.url
            self.assertEqual(browser.new_page().request.get(p.url).status, 404)
            p.click("#release")
            for name in ("family", "recipe", "memories", "notes"):
                p.click(f'.edit-pages a[href="#{name}"]')
                check(name, new_revision=True)
        saved = next(
            page for page in Page.objects.all() if saved_url.endswith(page.get_absolute_url())
        )
        self.assertFalse(saved.book.public)
        self.assertIsNotNone(saved.portrait_id)
        self.assertFalse(saved.portrait.memory.public)
        self.assertFalse(saved.book.memories.get(portrait=None).public)
        self.assertEqual(saved.doc["festivals"], ["春节", "冬至"])
        self.assertEqual(errors, [])

    def test_failed_save_resumes_in_fresh_tab_until_private_save_succeeds(self):
        from django.contrib.auth.models import User

        from .models import Family

        raw = (Path(__file__).parent / "fixtures/chatgpt-measures.txt").read_text()
        changes = {
            "title": "私房玉米拌饭",
            "pride": "这碗饭\n我最喜欢！",
            "notes": "留一勺玉米粒。",
            "relation": "小姨",
        }
        story = "她总把花碗留给我。"
        pending = "[ja:1] unfinished-private-reply"
        doc = {**json.loads(raw)["recipe"], **changes}
        english = ["English " + text for text in lines(doc)]
        record = self.live_server_url + "/record/"
        resume = "#resume-drafts button[data-resume]"
        notes = '.edit-pages a[href="#notes"]'

        def reject_save(route):
            if route.request.headers.get("x-album-save") == "preview":
                route.fulfill(status=400, json={"error": "TEST rejected save"})
            else:
                route.continue_()

        for engine in ("chromium", "webkit"):
            cache.clear()
            errors = []
            user = User.objects.create_user(f"recover-{engine}")
            family = Family.objects.create(name="TEST", manager=user)
            self.client.force_login(user)
            with self.subTest(engine=engine):
                with sync_playwright() as pw, getattr(pw, engine).launch() as browser:
                    context = browser.new_context(
                        locale="zh-CN", viewport={"width": 375, "height": 850}
                    )
                    context.add_cookies(
                        [
                            dict(
                                name="sessionid",
                                value=self.client.cookies["sessionid"].value,
                                url=self.live_server_url,
                            )
                        ]
                    )
                    context.set_default_timeout(5000)
                    context.on("weberror", lambda event: errors.append(str(event.error)))
                    p = context.new_page()
                    p.goto(record)
                    p.click("#bring")
                    p.fill("#raw", raw)
                    p.click("button[name=import]")
                    p.fill("#id_relation", changes["relation"])
                    sample_cover(p)
                    p.fill("#id_missing_title", changes["title"])
                    open_pride(p)
                    p.fill("#id_pride", changes["pride"])
                    p.fill("#memory-rows textarea", story)
                    p.uncheck("[name=publish_memories]")
                    p.click(notes)
                    p.fill("[data-doc=notes]", changes["notes"])
                    p.click(PUBLISH_RECIPE)
                    p.fill("[data-reply-language=en]", numbered_translation("en", english))
                    expect(p.locator("[data-edit-language=en]")).to_be_visible()
                    p.click("#optional-translations summary")
                    p.fill("[data-reply-language=ja]", pending)
                    p.route("**/record/**", reject_save)
                    p.click(PRIVATE_SAVE)
                    expect(p.locator("#save")).to_contain_text("TEST rejected save")
                    p.close()

                    fresh = context.new_page()
                    saves = []
                    fresh.on(
                        "request",
                        lambda request: (
                            saves.append(request.url)
                            if request.headers.get("x-album-save")
                            else None
                        ),
                    )
                    fresh.goto(record)
                    expect(fresh.locator(resume)).to_be_visible()
                    stored = fresh.evaluate("JSON.stringify(localStorage)")
                    for value in [
                        story,
                        pending,
                        doc["title"],
                        doc["notes"],
                        doc["cook"],
                        "我最喜欢",
                    ]:
                        self.assertNotIn(value, stored)
                    fresh.click(resume)
                    expect(fresh.locator("#translation-page")).to_be_visible()
                    expect(fresh.locator("#draft-status")).to_contain_text("照片")
                    if not fresh.locator("[data-reply-language=ja]").is_visible():
                        fresh.click("#optional-translations summary")
                    expect(fresh.locator("[data-reply-language=ja]")).to_have_value(pending)
                    fresh.click("[data-edit-language=en]")
                    fields = fresh.locator("[data-lines=en] textarea")
                    self.assertEqual(
                        fields.evaluate_all("rows => rows.map(row => row.value)"), english
                    )
                    fresh.click("#translation-back")
                    expect(fresh.locator("[data-doc=notes]")).to_have_value(doc["notes"])
                    open_pride(fresh)
                    expect(fresh.locator("#id_pride")).to_have_value(doc["pride"])
                    expect(fresh.locator("#memory-rows textarea")).to_have_value(story)
                    expect(fresh.locator("[name=publish_memories]")).not_to_be_checked()
                    fresh.click('.edit-pages a[href="#family"]')
                    expect(fresh.locator("#id_relation")).to_have_value(doc["relation"])
                    fresh.click('.edit-pages a[href="#recipe"]')
                    expect(fresh.locator("#id_missing_title")).to_have_value(doc["title"])
                    self.assertEqual(
                        fresh.locator("#id_image").evaluate("el => el.files.length"), 0
                    )
                    sample_cover(fresh)
                    fresh.click(notes)
                    self.assertEqual(saves, [])
                    fresh.click(PRIVATE_SAVE)
                    expect(fresh.locator("#release")).to_be_visible()
                    self.assertFalse(
                        fresh.evaluate(
                            "Object.keys(localStorage).some(k => k.startsWith('mama-recovery:'))"
                        )
                    )
                    fresh.goto(record)
                    expect(fresh.locator(resume)).to_have_count(0)
                saved = Page.objects.get(book__family=family)
                self.assertFalse(saved.book.public)
                self.assertFalse(saved.approved)
                self.assertFalse(saved.portrait.memory.public)
                self.assertEqual(saved.book.memories.get(portrait=None, public=False).text, story)
                self.assertEqual(saved.translations, {"en": english})
                for key, value in doc.items():
                    self.assertEqual(saved.doc[key], value)
                self.assertEqual(errors, [])

    def test_unsubmitted_import_reloads_without_sending_it(self):
        cache.clear()
        errors = []
        raw = "第一段\n第二段 · 还在整理"
        with sync_playwright() as pw, pw.chromium.launch() as browser:
            p = household(browser, self.live_server_url, errors, "raw-draft", "zh-CN", 375)
            p.click("#bring")
            posts = []
            p.on("request", lambda r: posts.append(r.url) if r.method == "POST" else None)
            p.fill("#raw", raw)
            p.reload()
            expect(p.locator("#raw")).to_have_value(raw)
            p.goto(self.live_server_url + "/record/")
            p.click("#bring")
            expect(p.locator("#raw")).to_have_value(raw)
            p.fill("#raw", "")
            p.reload()
            expect(p.locator("#raw")).to_have_value("")
            self.assertEqual(posts, [])
            self.assertEqual(errors, [])

    def test_public_translated_recipe_details_and_separate_family_story(self):
        cache.clear()
        errors = []
        dish = {
            "title": "团圆饭",
            "cook": "测试大厨",
            "language": "zh",
            "country": "CN",
            "region": "浙江",
            "ingredients": [{"name": "大米", "amount": "100", "unit": "g"}],
            "steps": ["把饭煮熟。"],
        }
        pride = "米粒透亮！"
        tools = "铸铁锅"
        portion = "2 小碗"
        relation = "小姨"
        festivals = ["春节", "冬至"]
        story = "小时候，小姨总把第一碗饭留给我。"
        source = [
            dish["title"],
            pride,
            tools,
            "大米",
            dish["steps"][0],
            portion,
            relation,
            *festivals,
        ]
        translated = [
            "Reunion rice",
            "Every grain shines!",
            "Cast iron pot",
            "Rice",
            "Cook the rice.",
            "2 small bowls",
            "My youngest aunt",
            "Lunar New Year",
            "Winter Solstice",
        ]
        translated_story = "When I was little, my aunt always saved the first bowl for me."
        with sync_playwright() as pw, pw.chromium.launch() as browser:
            owner = household(browser, self.live_server_url, errors, "family-story", "zh-CN", 375)
            owner.context.grant_permissions(["clipboard-read", "clipboard-write"])
            owner.click("#bring")
            owner.fill("#raw", json.dumps({"format": "mama/1", "recipe": dish}, ensure_ascii=False))
            owner.click("button[name=import]")
            owner.fill("#id_relation", relation)
            sample_cover(owner)
            owner.fill("[data-doc=yield_text]", portion)
            open_pride(owner)
            owner.fill("#id_pride", pride)
            owner.fill("#memory-rows textarea", story)
            expect(owner.locator("[name=publish_memories]")).to_be_checked()
            owner.click('.edit-pages a[href="#notes"]')
            owner.fill("[data-doc=tools]", tools)
            owner.fill("#id_festivals", "、".join(festivals))
            owner.click(PUBLISH_RECIPE)
            owner.click("[data-copy-language=en]")
            request = owner.evaluate("navigator.clipboard.readText()")
            expected = numbered_translation("en", [*source, story])
            self.assertTrue(request.endswith("\n" + expected), request)
            # Revisit the visibility choice after copying. No stale public story may remain.
            owner.click("#translation-back")
            open_pride(owner)
            owner.uncheck("[name=publish_memories]")
            owner.click('.edit-pages a[href="#notes"]')
            owner.click(PUBLISH_RECIPE)
            owner.click("[data-copy-language=en]")
            private_request = owner.evaluate("navigator.clipboard.readText()")
            self.assertNotIn(story, private_request)
            self.assertTrue(private_request.endswith("\n" + numbered_translation("en", source)))
            owner.click("#translation-back")
            open_pride(owner)
            owner.check("[name=publish_memories]")
            owner.click('.edit-pages a[href="#notes"]')
            owner.click(PUBLISH_RECIPE)
            owner.click("[data-copy-language=en]")
            self.assertEqual(owner.evaluate("navigator.clipboard.readText()"), request)
            owner.fill(
                "[data-reply-language=en]",
                numbered_translation("en", [*translated, translated_story]),
            )
            expect(owner.locator("[data-edit-language=en]")).to_be_visible()
            owner.click(PUBLISH_RECIPE)
            expect(owner.locator(".party")).to_be_visible()

            guest = browser.new_page(locale="en", viewport={"width": 375, "height": 850})
            guest.goto(owner.locator(".party-close").evaluate("a => a.href"))
            expect(guest.locator(".dish-title")).to_have_text(translated[0], use_inner_text=True)
            for value in (translated[2], translated[5]):
                expect(guest.locator("#recipe")).to_contain_text(value, use_inner_text=True)
            expect(guest.locator(".tag-links a")).to_have_text(
                ["#" + value for value in translated[6:]], use_inner_text=True
            )
            expect(guest.locator(".family-memories .memory")).to_have_text(
                translated_story, use_inner_text=True
            )
            # Audit every rendered line including open disclosures, without
            # treating native names in the language dropdown as article text.
            guest.evaluate("document.querySelectorAll('details').forEach(d => d.open = true)")
            self.assertNotRegex(
                "\n".join(
                    line
                    for line in guest.locator("body").inner_text().splitlines()
                    if line not in {"中文", "日本語"}
                ).replace(dish["cook"], ""),
                r"[一-鿿]",
            )
            guest.click(".family-memories a.entry")
            expect(guest.locator(".family-memory .memory")).to_have_text(translated_story)
            self.assertNotRegex(
                "\n".join(
                    line
                    for line in guest.locator("body").inner_text().splitlines()
                    if line not in {"中文", "日本語"}
                ).replace(dish["cook"], ""),
                r"[一-鿿]",
            )
        page = Page.objects.get(approved=True)
        self.assertEqual(lines(page.doc), source)
        self.assertEqual(page.translations, {"en": translated})
        memory = page.book.memories.get(portrait=None)
        self.assertTrue(memory.public)
        self.assertEqual(memory.text, story)
        self.assertEqual(memory.translations, {"en": [translated_story]})
        self.assertEqual(errors, [])

    def test_publish_multiline_story_translated_before_or_after_private_save(self):
        cache.clear()
        errors = []
        raw = (Path(__file__).parent / "fixtures/chatgpt-measures.txt").read_text()
        pride = "花碗里的味道！"
        story = "小时候，阿姨总用那只碗。\n\n她说：“别抢。”\n\n后来，碗给了我。"
        imported = json.loads(raw)
        imported["recipe"]["city"] = "杭州"
        raw = json.dumps(imported, ensure_ascii=False)
        translated = 'My aunt always used that bowl when I was little.\n\n"Wait your turn," she said.\n\nLater, the bowl was mine.'
        source = lines({**json.loads(raw)["recipe"], "pride": pride, "relation": "阿姨"})
        expected = numbered_translation("en", [*source, story])
        recipe = [f"EN {text}" for text in source]
        self.assertEqual(source[-1], "杭州")
        recipe[-1] = "Hangzhou"
        reply = numbered_translation("en", [*recipe, translated])
        notes = '.edit-pages a[href="#notes"]'
        with sync_playwright() as pw, pw.chromium.launch() as browser:
            for before in (True, False):
                with self.subTest(translate_before_save=before):
                    owner = household(
                        browser, self.live_server_url, errors, f"story-{int(before)}", "zh-CN", 375
                    )
                    owner.context.grant_permissions(["clipboard-read", "clipboard-write"])
                    owner.click("#bring")
                    owner.fill("#raw", raw)
                    owner.click("button[name=import]")
                    owner.fill("#id_relation", "阿姨")
                    sample_cover(owner)
                    open_pride(owner)
                    owner.fill("#id_pride", pride)
                    owner.fill("#memory-rows textarea", story)
                    owner.click(notes)
                    if before:
                        owner.click(PUBLISH_RECIPE)
                        owner.click("[data-copy-language=en]")
                        self.assertTrue(
                            owner.evaluate("navigator.clipboard.readText()").endswith(
                                "\n" + expected
                            )
                        )
                        owner.fill("[data-reply-language=en]", reply)
                        expect(owner.locator("[data-edit-language=en]")).to_be_visible()
                    owner.click(PRIVATE_SAVE)
                    expect(owner.locator("#release")).to_be_visible()
                    guest = browser.new_page(locale="en", viewport={"width": 375, "height": 850})
                    self.assertEqual(guest.request.get(owner.url).status, 404)
                    owner.bring_to_front()
                    owner.click("#release")
                    open_pride(owner)
                    expect(owner.locator("[name=publish_memories]")).to_be_checked()
                    expect(owner.locator("#memory-rows textarea")).to_have_value(story)
                    owner.click(notes)
                    owner.click(PUBLISH_RECIPE)
                    owner.click("[data-copy-language=en]")
                    prompt = owner.evaluate("navigator.clipboard.readText()")
                    self.assertTrue(prompt.endswith("\n" + expected), prompt)
                    if not before:
                        expect(owner.locator("[data-edit-language=en]")).to_be_hidden()
                        owner.fill("[data-reply-language=en]", reply)
                    owner.click("[data-edit-language=en]")
                    expect(owner.locator("[data-lines=en] textarea").last).to_have_value(translated)
                    owner.click(PUBLISH_RECIPE)
                    expect(owner.locator(".party")).to_be_visible()
                    guest.goto(owner.locator(".party-close").evaluate("a => a.href"))
                    memory = guest.locator(".family-memories .memory")
                    expect(memory).to_be_visible()
                    self.assertEqual(memory.inner_text(), translated)
                    self.assertIn("Hangzhou", guest.locator(".story-meta").inner_text())
                    guest.close()
                    owner.close()
        self.assertEqual(Page.objects.filter(approved=True).count(), 2)
        for page in Page.objects.filter(approved=True):
            self.assertEqual(page.translations, {"en": recipe})
            item = page.book.memories.get(portrait=None)
            self.assertTrue(item.public)
            self.assertEqual(item.text.replace("\r\n", "\n"), story)
            self.assertEqual(item.translations, {"en": [translated]})
        self.assertEqual(errors, [])
