"""Loopback regression only. Never counts as a mainland or WeChat field run."""

import re
import secrets
from pathlib import Path

from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.core.cache import cache
from playwright.sync_api import expect, sync_playwright

from .browser import PRIVATE_SAVE, PUBLISH_RECIPE, add_test_english, fill_signup_code, open_pride


def camera_image(size=(5712, 4284), fmt="JPEG"):
    import io

    from PIL import Image

    # Half dark, half light. Orientation 6 should turn the left half into the top.
    image = Image.new("L", size, 255)
    image.paste(0, (0, 0, size[0] // 2, size[1]))
    metadata = Image.Exif()
    metadata[274] = 6
    metadata[270] = "private camera note"
    out = io.BytesIO()
    image.save(out, fmt, exif=metadata)
    ext = fmt.lower()
    return dict(name=f"camera.{ext}", mimeType=f"image/{ext}", buffer=out.getvalue())


class SameOriginJourney(StaticLiveServerTestCase):
    def test_chromium(self):
        self.journey("chromium")

    def test_webkit(self):
        self.journey("webkit")

    def test_language_submit_without_scripts(self):
        with sync_playwright() as pw:
            for engine in (pw.webkit, pw.chromium):
                browser = engine.launch()
                try:
                    reader = browser.new_page(
                        java_script_enabled=False,
                        is_mobile=True,
                        has_touch=True,
                        locale="zh-CN",
                        viewport={"width": 320, "height": 740},
                    )
                    reader.set_default_timeout(3000)
                    reader.goto(self.live_server_url + "/search/?q=test")
                    picker = reader.locator("nav .locale")
                    submit = reader.locator('nav form[action="/language/"] button')
                    expect(picker).to_have_css("opacity", "1")
                    picker.select_option("es")
                    submit.tap()
                    expect(reader.locator("html")).to_have_attribute("lang", "es")
                    expect(reader.locator('input[name="q"]')).to_have_value("test")
                    self.assertTrue(
                        reader.evaluate("document.documentElement.scrollWidth<=innerWidth")
                    )
                finally:
                    browser.close()

    def test_publish_and_hide_without_scripts(self):
        from django.contrib.auth.models import User

        from .models import Family

        base = self.live_server_url
        for name in ("chromium", "webkit"):
            user = User.objects.create_user(name)
            Family.objects.create(manager=user, name="TEST", home_country="CN")
            self.client.force_login(user)
            with sync_playwright() as tool:
                browser = getattr(tool, name).launch()
                try:
                    options = dict(
                        java_script_enabled=False,
                        locale="zh-CN",
                        is_mobile=True,
                        viewport={"width": 360, "height": 780},
                    )
                    owner = browser.new_page(**options)
                    visitor = browser.new_page(**options)
                    owner.context.add_cookies(
                        [
                            dict(
                                name="sessionid",
                                value=self.client.cookies["sessionid"].value,
                                url=base,
                            )
                        ]
                    )
                    owner.set_default_timeout(5000)
                    owner.goto(base + "/record/")
                    owner.click("#bring")
                    owner.fill("#raw", (Path(__file__).parent / "fixtures/direct.txt").read_text())
                    owner.click("button[name=import]")
                    owner.fill("#save #id_relation", "妈妈")
                    owner.fill("#save #id_pride", "测试家庭的手写宣言")
                    owner.set_input_files(
                        "#save #id_image",
                        camera_image(),
                    )
                    owner.fill('[name=translation_reply]', '{"en":["Test dish","Our pride","Unknown","Sample","Demonstration pending"]}')
                    owner.click(PUBLISH_RECIPE)
                    link = owner.locator(".party-close").evaluate("a=>a.href")
                    expect(owner.locator(".party-close")).to_be_visible()
                    expect(owner.locator(".party .share")).to_be_hidden(timeout=1200)
                    options = owner.locator("#party-options a")
                    expect(options).to_have_count(1)
                    expect(options).to_have_text("分享")
                    self.assertEqual(options.evaluate("a=>a.href"), link + "card/#share")
                    self.assertEqual(owner.request.get(link + "card/").status, 200)
                    self.assertEqual(owner.request.get(link + "thanks/setup/").status, 200)
                    self.assertEqual(visitor.goto(link).status, 200)
                    self.assertEqual(visitor.request.get(link + "picture/?shared=1").status, 200)
                    expect(visitor.locator(".full-photo img")).to_be_visible()
                    self.check_portrait(visitor.request.get(link + "picture/?shared=1").body())
                    owner.goto(link)
                    # A lazy photo must not push the privacy action out from under a tap.
                    held = []
                    owner.route("**/memory/*/image/", lambda route: held.append(route), times=1)
                    with owner.expect_request("**/memory/*/image/"):
                        owner.goto(link.split("/v/")[0]+"/memories/", wait_until="domcontentloaded")
                    hide = owner.locator("[value=hide]")
                    # Hold only the photo back. The theme determines text metrics
                    # independently of the album stylesheet that defines the grid.
                    expect(owner.locator(".reel:has(article)")).to_have_css("display", "grid")
                    expect(owner.locator("body")).to_have_css("font-family", re.compile("system-ui"))
                    expect(hide).to_be_visible()
                    before = hide.bounding_box()
                    self.assertEqual(len(held), 1)
                    held[0].continue_()
                    expect(owner.locator(".reel article img")).to_have_js_property(
                        "naturalWidth", 1080
                    )
                    self.assertEqual(hide.bounding_box(), before)
                    with owner.expect_response("**/memory/*/change/") as changed:
                        hide.click()
                    self.assertEqual(changed.value.status, 302)
                    expect(owner.locator("[value=preview]")).to_be_visible()
                    self.assertEqual(visitor.request.get(link + "picture/?shared=1").status, 404)
                    self.assertEqual(visitor.goto(link).status, 200)
                    expect(visitor.locator(".full-photo img")).to_have_count(0)
                finally:
                    browser.close()

    def check_portrait(self, data):
        import io

        from PIL import Image

        with Image.open(io.BytesIO(data)) as img:
            self.assertEqual(img.size, (1080, 1440))
            self.assertFalse(img.getexif())
            gray = img.convert("L")
            self.assertLess(gray.getpixel((540, 100)), 40)
            self.assertGreater(gray.getpixel((540, 1300)), 210)

    def test_native_heic_or_jpeg_reselection(self):
        for engine in ("chromium", "webkit"):
            with self.subTest(engine=engine):
                self.journey(engine, "HEIC")

    def test_rotated_webp(self):
        for engine in ("chromium", "webkit"):
            with self.subTest(engine=engine):
                self.journey(engine, "WEBP")

    def journey(self, engine, fmt="JPEG"):
        cache.clear()
        base = self.live_server_url
        external = []
        errors = []

        def guard(route):
            external.append(route.request.resource_type)
            route.abort()

        with sync_playwright() as tool:
            browser = getattr(tool, engine).launch()

            def mobile():
                context = browser.new_context(
                    locale="zh-CN",
                    is_mobile=True,
                    has_touch=True,
                    service_workers="block",
                    viewport={"width": 390, "height": 844},
                )
                # Leave local multipart bodies and blob previews to the browser.
                context.route(re.compile(r"^(?!" + re.escape(base) + r"/)https?://"), guard)
                context.add_init_script("""
                    for (const k of ['share','clipboard'])
                        Object.defineProperty(navigator,k,{value:undefined});
                """)
                page = context.new_page()
                page.set_default_timeout(6000)
                page.on("pageerror", lambda e: errors.append(str(e)))
                return page

            def photo(page):
                img = page.locator(".full-photo img, .honor-photo")
                expect(img).to_be_visible()
                self.assertTrue(img.evaluate("async i=>{await i.decode();return i.naturalWidth>0}"))
                return img.evaluate("i=>i.src")

            a = mobile()
            self.assertEqual(a.goto(base + "/").status, 200)
            a.goto(base + "/signup/")
            password = secrets.token_urlsafe(24)
            for key, value in dict(
                username=f"fieldtest{engine}@example.com",
                password1=password,
                password2=password,
                family="TEST",
            ).items():
                field = a.locator("#id_" + key)
                field.focus()
                expect(field).to_be_focused()
                field.fill(value)
                expect(field).to_have_value(value)
                field.blur()
            a.select_option("#id_country", "CN")
            fill_signup_code(a)
            a.check("#id_authority")
            a.locator("form:has(#id_family) button:not([type=button])").tap()
            expect(a).to_have_url(base + "/record/")
            draft = Path(__file__).parent / "fixtures/direct.txt"
            a.click("#bring")
            a.fill("#raw", draft.read_text(encoding="utf-8"))
            a.tap("button[name=import]")
            a.fill("#id_relation", "妈妈")
            open_pride(a)
            a.fill("#id_pride", "测试家庭的手写宣言")
            a.click('.edit-pages a[href="#recipe"]')
            expect(a.locator("#id_permission")).to_have_count(0)
            a.set_input_files("#id_image", camera_image((5001, 5000)))
            invalid = a.locator("#id_image:invalid")
            expect(invalid).to_have_count(1)
            a.click('.edit-pages a[href="#notes"]')
            a.tap(PRIVATE_SAVE)
            open_pride(a)
            expect(a.locator("#id_pride")).to_have_value("测试家庭的手写宣言")
            a.click('.edit-pages a[href="#recipe"]')
            a.tap(".clear-selection")
            expect(invalid).to_have_count(0)
            a.set_input_files(
                "#id_image",
                dict(name=f"camera.{fmt.lower()}", mimeType="image/jpeg", buffer=b"broken"),
            )
            expect(invalid).to_have_count(1)
            heic = None
            supported = False
            if fmt == "HEIC":
                # Synthetic 1200×1600 black/white halves, encoded with macOS sips.
                heic = (draft.parent / "halves.heic").read_bytes()
                a.set_input_files(
                    "#id_image", dict(name="halves.heic", mimeType="image/heic", buffer=heic)
                )
                supported = a.locator("#id_image").evaluate("""async input=>{
                    const img=new Image();
                    img.src=URL.createObjectURL(input.files[0]);
                    try { await img.decode(); return img.naturalWidth===1200; }
                    catch { return false; }
                    finally { URL.revokeObjectURL(img.src); }
                }""")
                if supported:
                    expect(a.locator("#id_image")).to_have_attribute(
                        "accept", re.compile("image/heic")
                    )
                else:
                    expect(invalid).to_have_count(1)
                    self.assertNotIn("heic", a.locator("#id_image").get_attribute("accept"))
                    a.tap(".clear-selection")
                    a.set_input_files("#id_image", camera_image())
            else:
                a.set_input_files("#id_image", camera_image(fmt=fmt))
            expect(a.locator(".upload-preview")).to_be_visible()
            self.assertTrue(
                a.locator(".upload-preview").evaluate("i=>i.naturalHeight>i.naturalWidth")
            )
            open_pride(a)
            expect(a.locator("#id_pride")).to_have_value("测试家庭的手写宣言")
            a.click('.edit-pages a[href="#recipe"]')
            # Distinguish the reservation and JPEG submission from the final
            # form navigation. Never log keys, form data or photo bytes.
            uploads = []
            original_sent = []

            def track(response):
                if heic and response.request.method == "POST":
                    original_sent.append(heic in (response.request.post_data_buffer or b""))
                if response.url == base + "/photos/upload/":
                    uploads.append(response.status)

            a.on("response", track)
            a.click('.edit-pages a[href="#notes"]')
            a.tap(PRIVATE_SAVE)
            expect(a.locator("#release")).to_be_visible()
            self.assertEqual(uploads, [200, 200])
            if heic:
                self.assertGreaterEqual(len(original_sent), 2)
                self.assertFalse(any(original_sent))
            photo(a)
            guest = mobile()
            self.assertEqual(guest.goto(a.url).status, 404)
            if supported:
                saved = a.url
                a.click('a[href$="/memories/"]')
                a.click(".keepsakes > details:first-of-type > summary")
                images = a.locator("[name=photos]")
                expect(images).to_have_attribute("accept", re.compile("image/heif"))
                images.set_input_files(
                    [
                        dict(name="halves.heif", mimeType="image/heif", buffer=heic),
                        camera_image((400, 300)),
                    ]
                )
                expect(a.locator(".picks img[src]")).to_have_count(2)
                expect(a.locator("[name=publish_memories]")).to_have_count(0)
                a.tap("form:has([name=photos]) > button")
                expect(a.locator(".reel article")).to_have_count(3)
                expect(a.locator(".reel article [value=preview]")).to_have_count(0)
                for url in a.locator(".reel article img").evaluate_all("els=>els.map(i=>i.src)"):
                    self.assertEqual(guest.request.get(url).status, 404)
                self.assertFalse(any(original_sent))
                a.goto(saved)
            a.tap('#release')
            a.click('.edit-pages a[href="#recipe"]')
            expect(a.locator("[name=use_private_cover]")).to_have_count(0)
            preview = a.locator(".previous-cover")
            expect(preview).to_have_js_property("naturalWidth", 360)
            self.assertTrue(preview.evaluate("async i=>{await i.decode();return i.naturalWidth>0}"))
            a.click('.edit-pages a[href="#notes"]')
            add_test_english(a)
            a.tap(PUBLISH_RECIPE)
            expect(a.locator(".party")).to_be_visible()
            option = a.locator("#party-options a")
            expect(option).to_have_count(1)
            expect(option).to_have_text("分享")
            expect(option).to_have_attribute("href", re.compile(r"/card/#share$"))
            book = a.locator(".party-close").evaluate("(el)=>el.href")
            a.tap(".party-close")
            expect(a).to_have_url(book)
            expect(a.locator(".full-photo img")).to_be_visible()
            self.assertEqual(guest.request.get(book + "picture/?shared=1").status, 200)
            expect(a.locator("#postcard .permalink")).to_have_count(0)
            expect(a.locator("#postcard .family-side")).to_have_attribute(
                "href", re.compile(r"/thanks/setup/$")
            )
            expect(a.locator("#save.make-card")).to_have_text("分享")
            a.tap("#save")
            expect(a.locator("dialog#share-view[open]")).to_be_visible()
            expect(a.locator("#poster")).to_be_visible(timeout=10000)
            a.tap("#send")
            link = a.locator("#message input").input_value()
            self.assertEqual(link, book + "card/")
            a.tap("#share-close")
            expect(a.locator("#poster[src], #poster-next[src]")).to_have_count(0)
            self.assertEqual(guest.goto(base + "/").status, 200)
            expect(guest.locator("body")).to_contain_text("测试家庭的手写宣言")
            self.assertEqual(guest.goto(link).status, 200)
            picture = photo(guest)
            self.check_portrait(guest.request.get(picture).body())
            expect(guest.locator(".scan-open")).to_be_in_viewport()
            guest.tap(".honor-photo")
            expect(guest).to_have_url(book)
            a.tap("button[value=withdraw]")
            expect(a.locator("#release")).to_be_visible()
            for path in [link, picture]:
                self.assertEqual(guest.goto(path).status, 404)
            browser.close()
        self.assertEqual(external, [])
        self.assertEqual(errors, [])


class CoverFlow(StaticLiveServerTestCase):
    """Small deterministic matte fixture. Real weights are also tested with local samples."""

    def setUp(self):
        from django.contrib.auth.models import User

        from .models import Family

        cache.clear()
        user = User.objects.create_user("cover-test")
        Family.objects.create(manager=user, name="TEST")
        self.client.force_login(user)

    def test_slow_connection_or_data_saver_keeps_model_optional(self):
        from .models import Portrait

        raw = (Path(__file__).parent / "fixtures/direct.txt").read_text()
        base = self.live_server_url
        sample = camera_image((480, 360))
        with sync_playwright() as pw:
            for engine in (pw.chromium, pw.webkit):
                with self.subTest(engine=engine.name), engine.launch() as browser:
                    page = browser.new_page(
                        is_mobile=True,
                        has_touch=True,
                        viewport={"width": 320, "height": 700},
                        locale="zh-CN" if engine == pw.webkit else "de",
                    )
                    page.context.add_cookies(
                        [
                            dict(
                                name="sessionid",
                                value=self.client.cookies["sessionid"].value,
                                url=base,
                            )
                        ]
                    )
                    page.set_default_timeout(5000)
                    page.add_init_script("""Object.defineProperty(navigator, "connection", {
                        value:{saveData:false,effectiveType:"4g"},configurable:true
                    })""")
                    requests = []

                    def block_model(route):
                        requests.append(route.request.url)
                        route.abort()

                    page.route("**/seg/**", block_model)
                    page.goto(base + "/record/")
                    page.click("#bring")
                    page.fill("#raw", raw)
                    page.tap("[name=import]")
                    open_pride(page)
                    page.fill("#id_pride", "TEST!")
                    page.click('.edit-pages a[href="#recipe"]')
                    choice = page.locator("#try-cover")
                    for signal in ("slow-2g", "2g", "3g", "saveData"):
                        page.evaluate(
                            """value=>{
                            navigator.connection.saveData=value==='saveData';
                            navigator.connection.effectiveType=value==='saveData'?'4g':value;
                        }""",
                            signal,
                        )
                        page.set_input_files("#id_image", sample)
                        expect(choice).to_be_visible(timeout=1800)
                        expect(page.locator(".upload-preview")).to_be_visible()
                        self.assertTrue(
                            page.evaluate("document.documentElement.scrollWidth<=innerWidth")
                        )
                        if signal != "saveData":
                            page.tap(".clear-selection")
                            expect(choice).to_be_hidden()
                    self.assertEqual(requests, [])
                    # Only a deliberate tap starts the optional worker. A failure must
                    # leave a usable photo and must not retry the download.
                    with page.expect_request("**/seg/matting.js"):
                        choice.tap()
                    expect(choice).to_be_hidden()
                    expect(page.locator(".upload-preview")).to_be_visible()
                    page.tap(".clear-selection")
                    # A browser may expose only the HTTP preference, without a connection API.
                    page.set_extra_http_headers({"Save-Data": "on"})
                    page.goto(base + "/record/")
                    page.click("#bring")
                    page.fill("#raw", raw)
                    page.tap("[name=import]")
                    open_pride(page)
                    page.fill("#id_pride", "TEST!")
                    page.click('.edit-pages a[href="#recipe"]')
                    page.evaluate(
                        "Object.defineProperty(navigator, 'connection', {value:undefined})"
                    )
                    page.set_input_files("#id_image", sample)
                    expect(choice).to_be_visible()
                    page.click('.edit-pages a[href="#notes"]')
                    page.tap(PRIVATE_SAVE)
                    expect(page.locator("#release")).to_be_visible()
                    self.assertEqual(requests, [base + "/static/seg/matting.js"])
        self.assertEqual(["mask" in p.sizes for p in Portrait.objects.all()], [False, False])

    def test_cover_choices_and_failures(self):
        import io

        from PIL import Image

        from .models import Portrait

        base = self.live_server_url
        with sync_playwright() as pw:
            b = pw.chromium.launch()
            page = b.new_page(
                is_mobile=True, has_touch=True, viewport={"width": 360, "height": 770}
            )
            page.context.add_cookies(
                [
                    {
                        "name": "sessionid",
                        "value": self.client.cookies["sessionid"].value,
                        "url": base,
                    }
                ]
            )
            calls = []

            def worker(route):
                calls.append("worker")
                if mode == "comic":
                    return route.continue_()
                if mode == "offline":
                    return route.abort()
                if mode == "slow":
                    script = "onmessage=()=>{}"
                else:
                    script = """onmessage=()=>{
                        const matte=new Uint8ClampedArray(192*192);
                        for(let i=0;i<matte.length;i++)if(i%192<90)matte[i]=255;
                        postMessage(matte);
                    }"""
                return route.fulfill(content_type="application/javascript", body=script)

            page.route("**/seg/matting.js", worker)
            for i, mode in enumerate(("plain", "offline", "slow", "comic")):
                source = io.BytesIO()
                Image.new("RGB", (480, 320), (160, i * 50, 60)).save(source, "JPEG")
                sample = {"name": "test.jpg", "mimeType": "image/jpeg", "buffer": source.getvalue()}
                if mode == "comic":
                    sample["buffer"] = (Path(__file__).parent / "fixtures/family.jpg").read_bytes()
                calls.clear()
                page.goto(base + "/record/")
                page.click("#bring")
                page.fill("#raw", (Path(__file__).parent / "fixtures/direct.txt").read_text())
                page.click("[name=import]")
                page.fill("#id_relation", "妈妈")
                open_pride(page)
                page.fill("#id_pride", "A family quote")
                page.click('.edit-pages a[href="#recipe"]')
                with page.expect_request("**/seg/matting.js"):
                    page.set_input_files("#id_image", sample)
                if mode in ("plain", "comic"):
                    expect(page.locator("#cover-preview.layered")).to_be_visible(timeout=12000)
                    page.check("[value=plain]")
                    expect(page.locator("#cover-preview .lift")).to_have_count(0)
                    if mode == "comic":
                        page.check("[value=comic]")
                        expect(page.locator("#cover-preview .lift")).to_be_visible()
                else:
                    expect(page.locator(".upload-preview")).to_be_visible()
                page.click('.edit-pages a[href="#notes"]')
                page.tap(PRIVATE_SAVE)
                expect(page.locator("#release")).to_be_visible(timeout=5000)
                url = page.url
                mask = url + "picture/?mask=1&shared=1"
                self.assertEqual(page.request.get(mask).status, 404)
                self.assertEqual(calls, ["worker"])
            page.tap("#release")
            expect(page.locator("[name=use_private_cover]")).to_have_count(0)
            page.click('.edit-pages a[href="#notes"]')
            add_test_english(page)
            page.tap(PUBLISH_RECIPE)
            page.tap(".party-close")
            expect(page.locator("[value=withdraw]")).to_be_visible()
            url = page.url
            mask = url + "picture/?mask=1&shared=1"
            guest = b.new_page()
            guest.route("**/seg/**", lambda route: calls.append("unexpected"))
            page.goto(url.split("/v/")[0] + "/memories/")
            expect(page.locator("[value=hide]")).to_be_visible()
            self.assertEqual(guest.request.get(mask).status, 200)
            images = []
            guest.on("request", lambda req: images.append(req.url) if "/picture/" in req.url else None)
            for _ in range(2):
                images.clear()
                guest.goto(url)
                cover = guest.locator(".full-photo.layered img")
                expect(cover).to_be_visible()
                self.assertTrue(cover.evaluate("async img=>{await img.decode();return img.width>0}"))
                self.assertEqual(images, [url + "picture/?cover=1"])
                expect(guest.locator(".full-photo [data-cut],.full-photo .lift")).to_have_count(0)
            response = guest.request.get(images[0])
            self.assertEqual(response.headers["content-type"], "image/webp")
            self.assertIn("no-store", response.headers["cache-control"])
            page.tap("[value=hide]")
            expect(page.locator("[value=preview]")).to_have_count(2)
            self.assertEqual(guest.request.get(url + "picture/?cover=1").status, 404)
            self.assertEqual(guest.request.get(mask).status, 404)
            self.assertEqual(page.request.get(mask).status, 404)
            self.assertEqual(calls, ["worker"])
            b.close()
        self.assertEqual(
            ["mask" in item.sizes for item in Portrait.objects.order_by("pk")],
            [False, False, False, True, True],
        )

    def test_decoded_photo_before_cover_script(self):
        import io

        from PIL import Image

        photo = io.BytesIO()
        Image.new("RGB", (480, 320), "brown").save(photo, "JPEG")
        sample = dict(name="sample.jpg", mimeType="image/jpeg", buffer=photo.getvalue())
        raw = (Path(__file__).parent / "fixtures/direct.txt").read_text()
        with sync_playwright() as pw:
            for engine in (pw.chromium, pw.webkit):
                with self.subTest(engine=engine.name):
                    browser = engine.launch()
                    p = browser.new_page(is_mobile=True, viewport={"width": 375, "height": 810})
                    p.context.add_cookies(
                        [
                            dict(
                                name="sessionid",
                                value=self.client.cookies["sessionid"].value,
                                url=self.live_server_url,
                            )
                        ]
                    )
                    p.route(
                        "**/static/cover.js*",
                        lambda route: route.fulfill(content_type="application/javascript", body=""),
                    )
                    workers = []

                    def worker(route):
                        workers.append(route.request.url)
                        route.fulfill(
                            content_type="application/javascript",
                            body="""onmessage=()=>{
                            const mask=new Uint8ClampedArray(192*192);
                            for(let i=0;i<mask.length;i++)if(i%192<90)mask[i]=255;
                            postMessage(mask);
                        }""",
                        )

                    p.route("**/seg/matting.js", worker)
                    p.goto(self.live_server_url + "/record/")
                    p.click("#bring")
                    p.fill("#raw", raw)
                    p.click("[name=import]")
                    p.click('.edit-pages a[href="#recipe"]')
                    p.set_input_files("#id_image", sample)
                    expect(p.locator(".upload-preview")).to_be_visible()
                    self.assertFalse(workers)
                    p.unroute("**/static/cover.js*")
                    p.add_script_tag(url="/static/cover.js?late")
                    expect(p.locator("#cover-preview.layered")).to_be_visible(timeout=2500)
                    self.assertEqual(len(workers), 1)
                    open_pride(p)
                    p.fill("#id_pride", "TEST!")
                    p.click('.edit-pages a[href="#recipe"]')
                    p.route("**/photos/upload/", lambda route: route.abort())
                    p.click('.edit-pages a[href="#notes"]')
                    p.click(PRIVATE_SAVE)
                    zh = p.locator("html").get_attribute("lang").startswith("zh")
                    expect(p.locator("#save > [role=status]")).to_contain_text(
                        "重试" if zh else "Retry"
                    )
                    p.click('.edit-pages a[href="#recipe"]')
                    clear = p.locator(".clear-selection")
                    expect(clear).to_be_visible(timeout=1500)
                    expect(clear).to_have_accessible_name("移除照片" if zh else "Remove photo")
                    clear.click()
                    expect(clear).to_be_hidden()
                    expect(p.locator("#save > [role=status]")).to_be_empty()
                    open_pride(p)
                    expect(p.locator("#id_pride")).to_have_value("TEST!")
                    p.click('.edit-pages a[href="#recipe"]')
                    expect(p.locator("#cover-options")).to_be_hidden()
                    expect(p.locator("#id_permission")).to_have_count(0)
                    p.set_input_files("#id_image", sample)
                    expect(p.locator("#cover-preview.layered")).to_be_visible()
                    self.assertEqual(len(workers), 2)
                    clear.click()
                    p.click('.edit-pages a[href="#notes"]')
                    p.click(PRIVATE_SAVE)
                    expect(p.locator(".pride")).to_have_text("TEST!")
                    expect(p.locator(".full-photo")).to_have_count(0)
                    browser.close()
