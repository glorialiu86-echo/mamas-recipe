import io
import json
from unittest.mock import patch

from django.contrib.auth.models import User
from django.contrib.messages import get_messages
from django.core import mail
from django.core.cache import cache
from django.test import Client, TestCase, override_settings

from .email_login import account_key
from .models import Family


@override_settings(
    SIGNUP_MAIL_SOCKET="", EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend"
)
class RecipeEmail(TestCase):
    def setUp(self):
        cache.clear()
        self.address = "reader@example.org"
        self.reader = User.objects.create(username=account_key(self.address), email=self.address)
        self.family = Family.objects.create(manager=self.reader, name="读者家")
        self.book = self.family.books.create(public=True)
        self.doc = dict(
            cook="阿姨",
            title="炒米饭",
            pride="我爱阿姨的炒饭！",
            language="zh",
            country="CN",
            region="浙江",
            ingredients=[
                dict(name="鸡蛋", amount="50", unit="g", original="一个", basis="estimated")
            ],
            steps=["打蛋", "炒匀"],
            cues="闻到香味",
            conditions="炒锅",
            yield_text="两碗",
            substitutes="鸭蛋",
            storage="趁热吃",
            unknown="葱花要多少？",
            story="private-story",
        )
        self.page = self.book.pages.create(number=1, doc=self.doc, approved=True)
        self.draft = self.book.pages.create(number=2, doc={**self.doc, "title": "private-draft"})
        self.book.memories.create(kind="story", text="private-memory")
        self.client.force_login(self.reader)
        self.url = self.page.get_absolute_url() + "email/"
        self.draft_url = self.draft.get_absolute_url() + "email/"

    def test_reader_receives_only_visible_recipe_at_registered_email(self):
        visitor = "visitor@example.org"
        user = User.objects.create(username=account_key(visitor), email=visitor)
        Family.objects.create(manager=user, name="隔壁家")
        self.client.force_login(user)
        self.assertEqual(self.client.post(self.draft_url).status_code, 404)
        response = self.client.post(
            self.url,
            {"email": "elsewhere@example.org", "recipe": "foreign"},
            HTTP_ACCEPT_LANGUAGE="zh-CN",
        )
        self.assertRedirects(response, self.page.get_absolute_url(), fetch_redirect_response=False)
        self.assertEqual([m.level_tag for m in get_messages(response.wsgi_request)], ["success"])
        (msg,) = mail.outbox
        self.assertEqual(msg.to, [visitor])
        self.assertFalse(msg.attachments)
        for part in (
            "阿姨",
            "炒米饭",
            "鸡蛋",
            "50 g",
            "一个",
            "AI 估算",
            "1. 打蛋",
            "2. 炒匀",
            "炒锅",
            "闻到香味",
            "两碗",
            "鸭蛋",
            "趁热吃",
            "葱花要多少？",
            self.page.get_absolute_url(),
        ):
            self.assertIn(part, msg.body)
        for hidden in ("private-story", "private-memory", "private-draft", "foreign", self.address):
            self.assertNotIn(hidden, msg.body)
        self.book.public = False
        self.book.save()
        self.assertEqual(self.client.post(self.url).status_code, 404)
        self.assertEqual(len(mail.outbox), 1)

    def test_owner_can_send_private_draft_without_publishing_it(self):
        self.client.post(self.draft_url)
        self.client.post(self.draft_url)
        (msg,) = mail.outbox
        self.assertIn("private-draft", msg.body)
        self.assertEqual(msg.to, [self.address])
        self.assertEqual(Client().get(self.draft.get_absolute_url()).status_code, 404)
        self.assertEqual(self.book.pages.count(), 2)

    def test_login_post_csrf_and_verified_address_required(self):
        self.assertEqual(Client().post(self.url).status_code, 302)
        self.assertEqual(self.client.get(self.url).status_code, 405)
        protected = Client(enforce_csrf_checks=True)
        protected.force_login(self.reader)
        self.assertEqual(protected.post(self.url).status_code, 403)
        self.reader.email = "changed@example.org"
        self.reader.save()
        self.client.post(self.url)
        self.assertFalse(mail.outbox)

    @override_settings(SIGNUP_MAIL_SOCKET="/run/mama-mail.sock")
    def test_unconfirmed_socket_does_not_retry_or_fall_back(self):
        with patch("kitchen.recipe_email.socket.socket") as sock:
            connection = sock.return_value.__enter__.return_value
            connection.makefile.return_value = io.BytesIO(b"ERR\n")
            response = self.client.post(self.url)
            packet = json.loads(connection.sendall.call_args.args[0])
            self.assertEqual(set(packet), {"email", "recipe"})
            self.assertEqual(packet["email"], self.address)
            self.assertIn("炒米饭", packet["recipe"])
            self.assertEqual([m.level_tag for m in get_messages(response.wsgi_request)], ["error"])
            self.client.post(self.url)
            connection.sendall.assert_called_once()
            self.assertFalse(mail.outbox)
