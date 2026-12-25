"""Private mobile rehearsal only. Never point the public unit at this module."""

import hmac
import os
import re
import time
from http.cookies import CookieError, SimpleCookie
from pathlib import Path
from urllib.parse import parse_qs

from django.core.cache import cache

from album.wsgi import application as site

HOST = "mamasrecipe.fans"
COOKIE = "__Host-mama-preview"
CODE = os.environ["PREVIEW_CODE"]
END = int(os.environ["PREVIEW_UNTIL"])
TOKEN = hmac.digest(os.environ["SECRET_KEY"].encode(), f"{CODE}:{END}".encode(), "sha256").hex()
PAGE = Path(__file__).with_name("invite.html").read_bytes()
if len(CODE) < 10:
    raise RuntimeError("Missing preview credential")


def application(env, start_response):
    now = int(time.time())
    path = env["PATH_INFO"]

    def reply(status, body=b"", headers=()):
        start_response(
            status,
            [
                ("Content-Type", "text/html; charset=utf-8"),
                ("Cache-Control", "private, no-store"),
                (
                    "Content-Security-Policy",
                    "default-src 'none'; style-src 'unsafe-inline'; "
                    "frame-ancestors 'none'; form-action 'self'; base-uri 'none'",
                ),
                ("Referrer-Policy", "same-origin"),
                ("Content-Length", str(len(body))),
                *headers,
            ],
        )
        return [] if env["REQUEST_METHOD"] == "HEAD" else [body]

    if env.get("HTTP_HOST") != HOST or env.get("HTTP_X_FORWARDED_PROTO") != "https":
        return reply("400 Bad Request")
    if now >= END:
        return reply("410 Gone", "本轮内测已结束".encode())
    if path == "/admin" or path.startswith("/admin/"):
        return reply("404 Not Found")
    cookies = SimpleCookie()
    try:
        cookies.load(env.get("HTTP_COOKIE", ""))
    except CookieError:
        cookies.clear()
    token = cookies.get(COOKIE)
    if token and hmac.compare_digest(token.value.encode(), TOKEN.encode()):
        return site(env, start_response)
    if env["REQUEST_METHOD"] == "POST":
        if env.get("HTTP_ORIGIN") != "https://" + HOST:
            return reply("403 Forbidden")
        size = env.get("CONTENT_LENGTH", "")
        if not size.isdecimal() or len(size) > 4 or int(size) > 256:
            return reply("403 Forbidden")
        data = parse_qs(env["wsgi.input"].read(int(size)).decode("ascii", "ignore"))
        if "invite" not in data:
            return reply("403 Forbidden", "请重新打开内测链接".encode())
        key = "invite:" + env.get("HTTP_X_REAL_IP", "")
        cache.add(key, 0, 300)
        if cache.incr(key) > 12:
            return reply("429 Too Many Requests", "尝试次数过多，请五分钟后再试。".encode())
        if hmac.compare_digest(data["invite"][0].strip().upper().encode(), CODE.encode()):
            cookie = (
                f"{COOKIE}={TOKEN}; Path=/; Max-Age={END - now}; Secure; HttpOnly; SameSite=Lax"
            )
            target = path if re.fullmatch(r"/[a-zA-Z0-9_-]+(?:/[a-zA-Z0-9_-]+)*/?", path) else "/"
            return reply("303 See Other", headers=[("Set-Cookie", cookie), ("Location", target)])
        return reply(
            "403 Forbidden", PAGE.replace(b"<!--notice-->", "测试码不正确，请重试。".encode())
        )
    if env["REQUEST_METHOD"] not in ("GET", "HEAD"):
        return reply("403 Forbidden")
    return reply("200 OK" if path == "/" else "403 Forbidden", PAGE)
