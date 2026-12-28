"""Negotiate the interface separately from the family's preferred reading language."""

from django.conf import settings
from django.contrib.auth.signals import user_logged_in
from django.dispatch import receiver
from django.http import HttpResponseBadRequest
from django.middleware.locale import LocaleMiddleware
from django.utils import translation
from django.views.decorators.http import require_POST
from django.views.i18n import set_language as django_set_language

from .models import Family
from .translations import negotiate, primary


class LanguageMiddleware(LocaleMiddleware):
    def process_request(self, request):
        family = getattr(request.user, "family", None)
        request.reading_language = family.reading_language if family else ""
        saved = family.ui_language if family else ""
        ui, reading = negotiate(request, saved)
        request.reader_target = primary(request.reading_language) or reading
        translation.activate(ui)
        request.LANGUAGE_CODE = ui


@receiver(user_logged_in)
def remember_guest_choice(sender, request, user, **kwargs):
    # Carry an explicit choice onto a new account. Never store a guess from
    # Accept-Language or replace a choice made on another device at login.
    if request is None:
        return
    choice = request.COOKIES.get(settings.LANGUAGE_COOKIE_NAME)
    if choice in dict(settings.LANGUAGES):
        Family.objects.filter(manager=user, ui_language="").update(ui_language=choice)


@require_POST
def set_language(request):
    supported = dict(settings.LANGUAGES)
    changes = {}
    if "language" in request.POST:
        ui = request.POST["language"]
        if ui not in supported:
            return HttpResponseBadRequest()
        changes["ui_language"] = ui
        # A global switch applies to both the interface and the reading.
        changes["reading_language"] = ""
    if "reading_language" in request.POST:
        reading = request.POST["reading_language"]
        if (reading and reading not in supported) or not getattr(request.user, "family", None):
            return HttpResponseBadRequest()
        changes["reading_language"] = reading
    if not changes:
        return HttpResponseBadRequest()
    # Keep Django's same-origin redirect checks and 204 for unsaved forms.
    response = django_set_language(request)
    if request.user.is_authenticated:
        Family.objects.filter(manager=request.user).update(**changes)
    return response
