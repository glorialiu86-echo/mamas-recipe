"""Direct registration and shared links. Only loopback sockets and synthetic households."""

import secrets
import ssl
import subprocess
import tempfile
import threading
from pathlib import Path
from socketserver import ThreadingMixIn
from unittest.mock import patch
from wsgiref.simple_server import WSGIRequestHandler, WSGIServer, make_server

from django.contrib.auth.models import User
from django.contrib.staticfiles.handlers import StaticFilesHandler
from django.core.cache import cache
from django.test import TransactionTestCase
from playwright.sync_api import expect, sync_playwright

from kitchen.browser import fill_signup_code
from kitchen.models import Book, Family, Memory, Page, Tribute


class LocalServer(ThreadingMixIn, WSGIServer):
    daemon_threads = True


class QuietHandler(WSGIRequestHandler):
    def handle(self):
        # WebKit probes the loopback certificate before accepting the test context.
        try:
            self.connection.do_handshake()
        except (ssl.SSLError, ConnectionResetError):
            return
        super().handle()

    def log_message(self, *args):
        pass


class SharedEntry(TransactionTestCase):
    def setUp(self):
        cache.clear()
        family = Family.objects.create(manager=User.objects.create_user("tester"), name="Test")
        book = Book.objects.create(family=family, public=True)
        page = Page.objects.create(
            book=book,
            approved=True,
            number=1,
            doc=dict(
                title="测试菜",
                language="zh",
                region="浙江",
                country="CN",
                cook="测试",
                pride="测试宣言",
                ingredients=[],
                steps=["测试步骤", "第二步"],
            ),
            translations={"es": ["PLATO", "TEST", "PASO", "PASO DOS"]},
        )
        self.recipe = page.get_absolute_url()
        Tribute.objects.create(page=page, relation="daughter", enabled=True)
        self.memory = Memory.objects.create(
            book=book,
            kind="story",
            public=True,
            text="测试回忆",
            translations={"es": ["RECUERDO"]},
        ).get_absolute_url()

    def test_direct_signup_and_shared_views(self):
        from . import entry

        def app(env, respond):
            env["HTTP_X_FORWARDED_PROTO"] = "https"
            env["wsgi.url_scheme"] = "https"
            return entry.application(env, respond)

        with (
            tempfile.TemporaryDirectory() as tmp,
            make_server(
                "127.0.0.1", 0, app, server_class=LocalServer, handler_class=QuietHandler
            ) as server,
        ):
            key, cert = Path(tmp) / "test.key", Path(tmp) / "test.crt"
            subprocess.run(
                [
                    "openssl",
                    "req",
                    "-x509",
                    "-nodes",
                    "-newkey",
                    "rsa:2048",
                    "-days",
                    "1",
                    "-subj",
                    "/CN=127.0.0.1",
                    "-addext",
                    "subjectAltName=IP:127.0.0.1",
                    "-keyout",
                    key,
                    "-out",
                    cert,
                ],
                stderr=subprocess.DEVNULL,
                check=True,
            )
            tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            tls.load_cert_chain(cert, key)
            server.socket = tls.wrap_socket(
                server.socket, server_side=True, do_handshake_on_connect=False
            )
            host = f"127.0.0.1:{server.server_port}"
            base = "https://" + host
            worker = threading.Thread(target=server.serve_forever, daemon=True)
            worker.start()
            try:
                with (
                    patch.object(entry, "HOST", host),
                    patch.object(entry, "site", StaticFilesHandler(entry.site)),
                    sync_playwright() as pw,
                ):
                    for engine in (pw.webkit, pw.chromium):
                        cache.clear()
                        with engine.launch() as browser:
                            self.visit(browser, base)
            finally:
                server.shutdown()
                worker.join()

    def visit(self, browser, base):
        with browser.new_page(ignore_https_errors=True, locale="zh-CN") as page:
            for path in ("/admin", "/admin/", "/admin/login/"):
                self.assertEqual(page.request.get(base + path).status, 404)
            self.assertEqual(page.goto(base + "/signup/").status, 200)
            expect(page.locator("#id_authority")).not_to_be_checked()
            password = secrets.token_urlsafe(24)
            page.fill("#id_username", f"visitor-{browser.browser_type.name}@example.com")
            page.fill("#id_family", "测试家庭")
            page.fill("#id_password1", password)
            page.fill("#id_password2", password)
            page.select_option("#id_country", "CN")
            fill_signup_code(page)
            page.check("#id_authority")
            page.locator("form:has(#id_family) button:not([type=button])").click()
            expect(page).to_have_url(base + "/record/")

        for path, selector, text in [
            (self.recipe + "card/?lang=es", ".scan-card h1", "PLATO"),
            (self.recipe + "thanks/?lang=ja", "article h1 span", "娘が言うには、"),
            (self.recipe + "#step-2", "#step-2", None),
            (self.recipe + "?write=practice#write", "#write h3", "导入复现记录"),
            (self.recipe + "?read=es", ".dish-title .reading", "PLATO"),
            (self.memory + "?read=es", ".memory", "RECUERDO"),
        ]:
            with self.subTest(engine=browser.browser_type.name, path=path):
                p = browser.new_page(
                    locale="zh-CN",
                    is_mobile=True,
                    has_touch=True,
                    viewport=dict(width=320, height=740),
                    ignore_https_errors=True,
                )
                try:
                    p.set_default_timeout(5000)
                    target = base + path
                    self.assertEqual(p.goto(target).status, 200)
                    self.assertEqual(p.url, target)
                    if text is None:
                        expect(p.locator(selector)).to_be_in_viewport()
                        if selector == "#step-2":
                            p.tap("#one-step")
                            expect(p.locator("#step-count")).to_have_text("2 / 2")
                    else:
                        expect(p.locator(selector)).to_have_text(text)
                finally:
                    p.context.close()
