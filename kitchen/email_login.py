"""Verify ownership before creating an album. No pending account or password storage."""

import hashlib
import json
import secrets
import socket

from django import forms
from django.conf import settings
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.models import User
from django.core.cache import cache
from django.core.mail import send_mail
from django.http import JsonResponse
from django.utils.crypto import salted_hmac
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_POST

from .community import limited
from .templatetags.words import say as t


def account_key(address):
    # The built-in unique username has a 150-character limit. Keep email private
    # and support the full 254 characters without a separate identity table.
    return "mail_" + hashlib.sha256(address.encode()).hexdigest()


class Address(forms.EmailField):
    def __init__(self):
        super().__init__(
            max_length=254,
            widget=forms.EmailInput(attrs={"autocomplete": "username", "autocapitalize": "none"}),
        )

    def clean(self, value):
        address = super().clean(value).lower()
        if (
            not address.isascii()
            or "." not in address.rsplit("@", 1)[1]
            or address.startswith('"')
            or len(address.rsplit("@", 1)[0]) > 64
        ):
            raise forms.ValidationError(
                t("请填写有效邮箱。", "Enter a valid email."), code="invalid"
            )
        return address


class SignIn(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        field = self.fields["username"]
        field.label = t("邮箱", "Email")
        field.max_length = 254
        field.widget.attrs.update(maxlength=254, inputmode="email", autocapitalize="none")
        self.error_messages["invalid_login"] = t(
            "请核对邮箱和密码。", "Check your email and password."
        )

    def clean_username(self):
        value = self.cleaned_data["username"]
        if "@" in value:
            if User.objects.filter(username=value).exists():
                return value  # Existing username from before email registration.
            return account_key(value.lower())
        return value


def deliver(address, code):
    if settings.SIGNUP_MAIL_SOCKET:
        payload = json.dumps({"email": address, "code": code}).encode() + b"\n"
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
            client.settimeout(12)
            client.connect(settings.SIGNUP_MAIL_SOCKET)
            client.sendall(payload)
            with client.makefile("rb") as reply:
                return reply.readline(16) == b"OK\n"
    return (
        send_mail(
            "Mama’s Recipe",
            f"{code} — Mama’s Recipe 注册验证码，10 分钟内有效。\n"
            "Your sign-up code expires in 10 minutes. Ignore this if you did not request it.",
            None,
            [address],
        )
        == 1
    )


def challenge(request, address):
    return salted_hmac("signup", request.session.get("signup_nonce", "") + address).hexdigest()


@require_POST
@sensitive_post_parameters()
def send_code(request):
    try:
        address = Address().clean(request.POST.get("username"))
    except forms.ValidationError:
        return JsonResponse({"message": t("请填写有效邮箱。", "Enter a valid email.")}, status=400)
    key = account_key(address)
    if (
        limited("send:" + request.writer_key, 10, 3600)
        or not cache.add("cooldown:" + key, True, 60)
        or limited("hour:" + key, 5, 3600)
    ):
        return JsonResponse({"message": t("请稍后再试。", "Please try again later.")}, status=429)
    code = f"{secrets.randbelow(1000000):06d}"
    try:
        sent = deliver(address, code)
    except OSError:
        sent = False
    if not sent:
        cache.delete("cooldown:" + key)
        return JsonResponse(
            {
                "message": t(
                    "暂时无法发送验证码，请稍后再试。", "Could not send the code. Try again later."
                )
            },
            status=503,
        )
    request.session.setdefault("signup_nonce", secrets.token_hex(24))
    token = challenge(request, address)
    cache.set(token, salted_hmac(token, code).hexdigest(), 600)
    cache.set("tries:" + token, 0, 600)
    return JsonResponse(
        {"message": t("验证码已发送，10 分钟内有效。", "Code sent. It expires in 10 minutes.")}
    )


def verified(request, address, code):
    token = challenge(request, address)
    try:
        attempts = cache.incr("tries:" + token)
    except ValueError:
        return False
    expected = cache.get(token)
    return (
        attempts <= 5
        and expected
        and secrets.compare_digest(expected, salted_hmac(token, code).hexdigest())
    )
