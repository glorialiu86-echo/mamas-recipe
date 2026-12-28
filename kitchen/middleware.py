from django.conf import settings
from django.core.cache import cache
from django.http import HttpResponse

from .indexing import indexable
from .templatetags.words import say


def guard(get_response):
    def middleware(request):
        if request.method == "POST":
            ip = request.META.get("HTTP_X_REAL_IP") if not settings.DEBUG else None
            key = "writes:" + (ip or request.META.get("REMOTE_ADDR", ""))
            request.writer_key = key
            cache.add(key, 0, 60)
            if cache.incr(key) > 60:
                return HttpResponse(say("请一分钟后再试。", "Please try again in a minute."), status=429)
            if request.path in ("/login/", "/record/resume/") or (
                request.path == "/start/keep/" and request.POST.get("enter") == "login"
            ):
                from .community import limited

                if limited("login:" + key, 10, 600):
                    return HttpResponse(say("请稍后再试。", "Please try again later."), status=429)
        response = get_response(request)
        response.setdefault("Cache-Control", "private, no-store")
        response.setdefault(
            "X-Robots-Tag",
            "index, follow" if indexable(request, response) else "noindex, nofollow, noarchive",
        )
        response["Referrer-Policy"] = "same-origin"
        if not request.path.startswith("/admin/"):
            from urllib.parse import urlsplit

            origin = urlsplit(settings.PHOTO_ENDPOINT)
            direct = settings.PHOTO_BUCKET and not settings.PHOTO_RELAY
            images = f" {origin.scheme}://{origin.netloc}" if direct else ""
            if images and settings.PHOTO_STYLE == "virtual":
                images += f" {origin.scheme}://{settings.PHOTO_BUCKET}.{origin.netloc}"
            response["Content-Security-Policy"] = (
                f"default-src 'self'; img-src 'self' blob: data:{images}; "
                "object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'; "
                f"connect-src 'self'{images}"
            )
        return response

    return middleware
