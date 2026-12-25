from django.conf import settings
from django.core.cache import cache
from django.http import HttpResponse


def guard(get_response):
    def middleware(request):
        if request.method == "POST":
            ip = request.META.get("HTTP_X_REAL_IP") if not settings.DEBUG else None
            key = "writes:" + (ip or request.META.get("REMOTE_ADDR", ""))
            cache.add(key, 0, 60)
            if cache.incr(key) > 60:
                return HttpResponse("Please try again in a minute.", status=429)
        response = get_response(request)
        response["Cache-Control"] = "private, no-store"
        response["Referrer-Policy"] = "same-origin"
        if not request.path.startswith("/admin/"):
            response["Content-Security-Policy"] = (
                "default-src 'self'; img-src 'self' blob: data:; "
                "object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'; "
                "connect-src 'self' https:"
            )
        return response

    return middleware
