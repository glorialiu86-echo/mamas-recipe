"""Email the selected recipe to the signed-in reader's verified address."""

import json
import socket

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.http import Http404
from django.shortcuts import redirect
from django.views.decorators.http import require_POST

from . import community, measures, places
from .email_login import Address, account_key
from .templatetags.words import say as t


def recipe_text(request, page):
    doc = page.doc
    roots = places.location(doc["country"], doc.get("region", "")) if doc.get("country") else ""
    byline = " · ".join(
        filter(None, [page.book.family.name, doc.get("cook"), roots, doc.get("city")])
    )
    sections = [
        doc.get("title") or t("还没取名的家常菜", "An unnamed family dish"),
        byline,
        doc.get("pride"),
    ]
    if doc.get("ingredients"):
        sections.append(
            t("食材", "Ingredients")
            + "\n"
            + "\n".join("• " + measures.describe(item) for item in doc["ingredients"])
        )
    if doc.get("steps"):
        sections.append(
            t("做法", "Method")
            + "\n"
            + "\n".join(f"{i}. {step}" for i, step in enumerate(doc["steps"], 1))
        )
    for key, title in (
        ("notes", t("补充说明", "Additional notes")),
        ("cues", t("怎么判断", "What to look for")),
        ("tools", t("工具", "Kitchen tools")),
        ("conditions", t("制作条件", "Cooking conditions")),
        ("yield_text", t("份量", "Yield")),
        ("substitutes", t("替代材料", "Substitutions")),
        ("storage", t("保存方法", "Storage")),
        ("unknown", t("还要问家人的事", "Open questions")),
    ):
        if doc.get(key):
            sections.append(f"{title}\n{doc[key]}")
    for source in page.credits:
        sections.append(t("手艺传自", "Adapted from") + f" · {source['family']}\n{source['url']}")
    sections.append("Mama’s Recipe\n" + request.build_absolute_uri(page.get_absolute_url()))
    return "\n\n".join(filter(None, sections))


def deliver(address, text):
    payload = json.dumps({"email": address, "recipe": text}, ensure_ascii=False).encode() + b"\n"
    if len(payload) > 1024 * 1024:
        return False
    if settings.SIGNUP_MAIL_SOCKET:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
            client.settimeout(12)
            client.connect(settings.SIGNUP_MAIL_SOCKET)
            client.sendall(payload)
            with client.makefile("rb") as reply:
                return reply.readline(16) == b"OK\n"
    # No SMTP credentials or fallback delivery path on the web worker.
    return settings.EMAIL_BACKEND == "django.core.mail.backends.locmem.EmailBackend" and (
        send_mail("Mama’s Recipe", text, None, [address]) == 1
    )


@login_required
@require_POST
def send(request, pk, v):
    from .views import read

    page = read(request, pk, v)
    if not (page.doc.get("ingredients") or page.doc.get("steps")):
        raise Http404
    try:
        address = Address().clean(request.user.email)
    except ValidationError:
        address = ""
    # Legacy usernames could carry an unverified email field.
    if address and request.user.username == account_key(address):
        if (
            not cache.add(f"recipe-mail:{request.user.pk}", True, 60)
            or community.limited(f"recipe-mail-hour:{request.user.pk}", 5, 3600)
            or community.limited("recipe-mail-ip:" + request.writer_key, 10, 3600)
        ):
            messages.error(request, t("请稍后再试。", "Please try again later."))
            return redirect(page)
        try:
            sent = deliver(address, recipe_text(request, page))
        except OSError:
            sent = False
        if sent:
            messages.success(
                request, t("菜谱已发送至注册邮箱。", "Recipe sent to your registered email.")
            )
            return redirect(page)
    messages.error(
        request,
        t("菜谱暂时无法发送，请稍后再试。", "Could not send the recipe. Please try again later."),
    )
    return redirect(page)
