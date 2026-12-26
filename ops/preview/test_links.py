"""Private invitation tests. Only loopback sockets and synthetic households."""

import os
import secrets
import ssl
import subprocess
import tempfile
import threading
import time
from pathlib import Path
from socketserver import ThreadingMixIn
from unittest.mock import patch
from wsgiref.simple_server import WSGIRequestHandler, WSGIServer, make_server

from django.contrib.auth.models import User
from django.contrib.staticfiles.handlers import StaticFilesHandler
from django.core.cache import cache
from django.test import TransactionTestCase
from playwright.sync_api import expect, sync_playwright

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

    def test_invited_visitors_reach_the_shared_view(self):
        with patch.dict(
            os.environ,
            SECRET_KEY=secrets.token_hex(),
            PREVIEW_CODE="TEST-ONLY-LOCAL",
            PREVIEW_UNTIL=str(int(time.time()) + 120),
        ):
            from . import gate

        card = self.recipe + "card/"
        self.assertEqual(
            gate.shared_target(card, "lang=original&from=group"), card + "?lang=original"
        )
        self.assertEqual(gate.shared_target(card, "lang=es&lang=ja"), card)
        self.assertEqual(gate.shared_target(self.memory, "write=practice&lang=en"), self.memory)
        self.assertEqual(
            gate.shared_target(self.recipe, "write=1&read=fr"), self.recipe + "?read=fr&write=1"
        )

        def app(env, respond):
            env["HTTP_X_FORWARDED_PROTO"] = "https"
            return gate.application(env, respond)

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
                    patch.object(gate, "HOST", host),
                    patch.object(gate, "site", StaticFilesHandler(gate.site)),
                    sync_playwright() as pw,
                ):
                    for engine in (pw.webkit, pw.chromium):
                        # Each engine represents an independent group of invited visitors.
                        cache.clear()
                        with engine.launch() as browser:
                            self.visit(browser, base, gate.CODE)
            finally:
                server.shutdown()
                worker.join()

    def visit(self, browser, base, code):
        for path, selector, text in [
            ("/start/#raw", "#raw", None),
            ("/start/#export-copy", "#export-copy", None),
            (self.recipe + "card/?lang=es", "#poster-lang", "es"),
            (self.recipe + "thanks/?lang=ja", "#poster-lang", "ja"),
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
                    link, fragment, anchor = target.partition("#")
                    joiner = "&" if "?" in link else "?"
                    entry = p.goto(link + joiner + "utm_source=test" + fragment + anchor)
                    self.assertEqual(entry.status, 403)
                    p.fill("[name=invite]", code)
                    with p.expect_navigation() as result:
                        p.tap("button")
                    self.assertEqual(result.value.status, 200)
                    self.assertEqual(p.url, target)
                    if text is None:
                        expect(p.locator(selector)).to_be_in_viewport()
                        if selector == "#step-2":
                            p.tap("#one-step")
                            expect(p.locator("#step-count")).to_have_text("2 / 2")
                    elif selector == "#poster-lang":
                        expect(p.locator(selector)).to_have_value(text)
                    else:
                        expect(p.locator(selector)).to_have_text(text)
                finally:
                    p.context.close()
