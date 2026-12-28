"""Public preview entry behind the dedicated HTTPS proxy."""

from album.wsgi import application as site

HOST = "mamasrecipe.fans"


def application(env, start_response):
    path = env["PATH_INFO"]
    if env.get("HTTP_HOST") != HOST or env.get("HTTP_X_FORWARDED_PROTO") != "https":
        status = "400 Bad Request"
    elif path == "/admin" or path.startswith("/admin/"):
        status = "404 Not Found"
    else:
        return site(env, start_response)
    start_response(status, [("Content-Length", "0"), ("Cache-Control", "private, no-store")])
    return []
