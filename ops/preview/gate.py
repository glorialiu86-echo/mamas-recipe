"""Private mobile rehearsal only. Never point the public unit at this module."""

import hmac
import os
import re
import time
from http.cookies import CookieError, SimpleCookie
from pathlib import Path
from urllib.parse import parse_qs, urlencode

from django.core.cache import cache

from album.wsgi import application as site
from kitchen.relationships import LANGS

HOST = "mamasrecipe.fans"
COOKIE = "__Host-mama-preview"
CODE = os.environ["PREVIEW_CODE"]
END = int(os.environ["PREVIEW_UNTIL"])
TOKEN = hmac.digest(os.environ["SECRET_KEY"].encode(), f"{CODE}:{END}".encode(), "sha256").hex()
PAGE = Path(__file__).with_name("invite.html").read_bytes()
if len(CODE) < 10:
    raise RuntimeError("Missing preview credential")


def shared_target(path, query):
    """Keep the shared view across the invitation POST, without forwarding trackers."""
    if not re.fullmatch(r"/[a-zA-Z0-9_-]+(?:/[a-zA-Z0-9_-]+)*/?", path):
        return "/"
    version = r"/r/[0-9]+/v/[0-9]+/"
    params = parse_qs(query, keep_blank_values=True)
    selected = {}
    if re.fullmatch(version + r"(?:card|thanks)/", path):
        lang = params.get("lang", [])
        if len(lang) == 1 and lang[0] in (*LANGS, "original"):
            selected["lang"] = lang[0]
    recipe = re.fullmatch(version, path)
    if recipe or re.fullmatch(r"/memory/[0-9]+/", path):
        read = params.get("read", [])
        if len(read) == 1 and re.fullmatch("[a-z]{2,3}", read[0]):
            selected["read"] = read[0]
    if recipe and params.get("write") in (["1"], ["practice"]):
        selected["write"] = params["write"][0]
    return path + ("?" + urlencode(selected) if selected else "")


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
            target = shared_target(path, env.get("QUERY_STRING", ""))
            return reply("303 See Other", headers=[("Set-Cookie", cookie), ("Location", target)])
        return reply(
            "403 Forbidden", PAGE.replace(b"<!--notice-->", "测试码不正确，请重试。".encode())
        )
    if env["REQUEST_METHOD"] not in ("GET", "HEAD"):
        return reply("403 Forbidden")
    return reply("200 OK" if path == "/" else "403 Forbidden", PAGE)
